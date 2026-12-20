"""Python Host 端到端验证：经 WebSocket /rpc 走真实模型（对话 + 工具调用 + 审批流 + 用量）。

用法（先在 Host 所在环境设置 OVI_AGENT_* 模型配置并启动 `python -m ovi_agent.server`）：

    pip install websockets
    python scripts/e2e_rpc.py [ws://127.0.0.1:8765/rpc] [origin]

若测试自定义 OpenAI 兼容网关，修改脚本中的 MODEL_TEST 参数（provider/model/base_url/api_key）。
WebSocket 在启用 web_dir 时会校验 Origin，默认使用 http://127.0.0.1:8765。
"""
import asyncio
import json
import sys

import websockets

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8765/rpc"
ORIGIN = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8765"


class Client:
    def __init__(self, ws):
        self.ws = ws
        self.ids = 0
        self.pending = {}
        self.reader = asyncio.create_task(self._read())

    async def _read(self):
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                fut = self.pending.pop(msg.get("id"), None)
                if fut is None:
                    continue
                if "error" in msg:
                    fut.set_exception(RuntimeError(f"{msg['error']}"))
                else:
                    fut.set_result(msg["result"])
        except Exception as exc:
            for fut in list(self.pending.values()):
                if not fut.done():
                    fut.set_exception(exc)

    async def call(self, method, params=None):
        self.ids += 1
        fut = asyncio.get_running_loop().create_future()
        self.pending[self.ids] = fut
        await self.ws.send(json.dumps({"jsonrpc": "2.0", "id": self.ids, "method": method, "params": params or {}}))
        return await fut


def check(ok, message):
    if not ok:
        print("FAIL:", message)
        sys.exit(1)


async def main():
    async with websockets.connect(URL, max_size=16 * 1024 * 1024, origin=ORIGIN) as ws:
        c = Client(ws)
        info = await c.call("system.info")
        print("SYSTEM", info["version"], "rpcs=", len(info["rpc_methods"]))
        check(len(info["rpc_methods"]) == 70, f"expected 70 rpc methods, got {len(info['rpc_methods'])}")

        # 模型设置：使用自定义网关，单独传 key 做连通性测试
        await c.call("model_settings.update", {
            "default_provider": "qwen",
            "providers": [{"provider": "qwen", "model": "qwen4-35b-a3b",
                           "base_url": "http://172.19.138.78:4000/v1", "api_style": "chat_completions"}],
        })
        tested = await c.call("model_settings.test", {
            "provider": "qwen", "model": "qwen4-35b-a3b",
            "base_url": "http://172.19.138.78:4000/v1", "api_key": "sk-qwen4-4ecfa6d87da6957faf1380e883d857eb",
        })
        print("MODEL_TEST", tested)
        check(tested.get("success") is True, f"model test failed: {tested}")

        # 场景 1：真实对话 + 工具调用
        conv = await c.call("conversation.create", {"title": "Python 版端到端"})
        cid = conv["conversation"]["id"]
        sent = await c.call("conversation.send", {
            "conversation_id": cid,
            "content": "请用 list_files 工具列出当前工作区目录下的文件，然后用一句话总结。",
        })
        run = sent["run"]
        print("RUN", run["id"], "status=", run["status"], "stop=", run.get("stop_reason"))
        print("ANSWER", (sent.get("content") or "").replace("\n", " "))
        check(run["status"] == "completed", f"run not completed: {run}")
        check(bool(sent.get("content")), "empty answer")

        trace = await c.call("trace.get", {"run_id": run["id"]})
        events = trace["events"]
        model_requests = sum(1 for e in events if e.get("type") == "model_request")
        tool_calls = sum(1 for e in events if e.get("type") == "tool_call")
        tool_results = sum(1 for e in events if e.get("type") == "tool_result")
        print("TRACE events=", len(events), "model_requests=", model_requests,
              "tool_calls=", tool_calls, "tool_results=", tool_results)
        usage = trace["usage_summary"]
        print("USAGE main=", json.dumps(usage["main_agent"]))
        print("USAGE provider_total=", json.dumps(usage["provider_total"]))
        check(model_requests >= 1, "no model_request events")
        check(tool_calls >= 1, "model did not call list_files")

        # 场景 2：需要审批的 shell 工具
        conv2 = await c.call("conversation.create", {"title": "Python 版审批流"})
        cid2 = conv2["conversation"]["id"]
        send_task = asyncio.create_task(c.call("conversation.send", {
            "conversation_id": cid2,
            "content": "请用 shell 工具执行 echo hello-ovi 并把输出原样告诉我。",
        }))
        approval_id = None
        for _ in range(75):
            await asyncio.sleep(0.8)
            pending = await c.call("approval.list", {"status": "pending"})
            for item in pending["approvals"]:
                if item.get("tool_name") == "shell":
                    approval_id = item["id"]
                    print("APPROVAL_PENDING", approval_id, "args=", json.dumps(item.get("arguments"), ensure_ascii=False))
                    break
            if approval_id:
                break
        check(approval_id is not None, "no shell approval appeared within 60s")
        approved = await c.call("approval.approve", {"approval_id": approval_id, "scope": "once"})
        print("APPROVAL_APPROVED", approved["approval"]["status"])
        sent2 = await send_task
        run2 = sent2["run"]
        print("RUN2", run2["id"], "status=", run2["status"], "stop=", run2.get("stop_reason"))
        print("ANSWER2", (sent2.get("content") or "").replace("\n", " ")[:300])
        trace2 = await c.call("trace.get", {"run_id": run2["id"]})
        for e in trace2["events"]:
            if e.get("type") == "tool_result":
                tr = e["tool_result"]
                print("TOOL2", tr.get("tool_name"), "success=", tr.get("success"),
                      "output=", str(tr.get("output"))[:200].replace("\n", " | "))
        check(run2["status"] == "completed", f"run2 not completed: {run2}")

        print("PY_E2E_RESULT=PASS")
        c.reader.cancel()


asyncio.run(main())
