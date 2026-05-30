import json
from typing import AsyncGenerator, List
import httpx
from app.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from app.services.vector_service import vector_service

# 存储对话历史（简单内存存储，生产环境应换 Redis/DB）
chat_histories: dict = {}  # {doc_id: [{role, content}, ...]}

SYSTEM_PROMPT = """你是一个专业的文档问答助手。请根据提供的文档片段回答用户问题。

规则：
1. 仅根据提供的文档内容作答，不要编造信息
2. 如果文档中没有相关信息，请明确告知用户
3. 引用文档原文时，使用「」标注
4. 回答要简洁清晰，重点突出
5. 如果问题超出文档范围，礼貌地说明无法回答
6. 使用中文回答"""


def build_prompt(doc_id: str, question: str) -> tuple:
    """
    构建 RAG 提示词
    返回: (messages列表, 检索到的原文片段列表)
    """
    # 1. 检索相关片段
    sources = vector_service.search(doc_id, question)

    if not sources:
        return None, []

    # 2. 拼接文档上下文
    context = "\n\n---\n\n".join(
        [f"[片段{i+1}] {text}" for i, text in enumerate(sources)]
    )

    # 3. 构建消息
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"参考文档内容：\n\n{context}\n\n用户问题：{question}"},
    ]

    # 4. 加入历史对话（最近6轮）
    history = chat_histories.get(doc_id, [])
    if history:
        # 历史不重复加 system prompt，只保留最近的问答
        recent = history[-6:]
        messages = [messages[0]] + recent + [messages[1]]

    return messages, sources


async def ask_stream(doc_id: str, question: str) -> AsyncGenerator[str, None]:
    """
    流式问答：调用 DeepSeek API，逐块返回
    """
    messages, sources = build_prompt(doc_id, question)

    if messages is None:
        yield f"data: {json.dumps({'error': '未在文档中找到相关内容，请尝试换个问法。'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    # 调用 DeepSeek API（流式）
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            async with client.stream(
                "POST",
                f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": DEEPSEEK_MODEL,
                    "messages": messages,
                    "temperature": 0.3,
                    "max_tokens": 2048,
                    "stream": True,
                },
            ) as response:
                # 检查HTTP状态码：非200时读取错误详情并返回友好提示
                if response.status_code != 200:
                    error_detail = ""
                    try:
                        error_body = await response.aread()
                        error_json = json.loads(error_body)
                        error_detail = error_json.get("error", {}).get("message", str(error_json))
                    except Exception:
                        error_detail = await response.atext()
                    yield f"data: {json.dumps({'error': f'DeepSeek API 返回错误 (HTTP {response.status_code}): {error_detail}'})}\n\n"
                    yield "data: [DONE]\n\n"
                    return

                full_answer = ""

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]

                        if data_str == "[DONE]":
                            # 保存对话历史
                            _save_history(doc_id, question, full_answer)
                            # 发送来源引用
                            yield f"data: {json.dumps({'sources': sources[:2]})}\n\n"
                            yield "data: [DONE]\n\n"
                            return

                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                full_answer += content
                                yield f"data: {json.dumps({'content': content})}\n\n"
                        except json.JSONDecodeError:
                            continue

        except httpx.ConnectError:
            yield f"data: {json.dumps({'error': '无法连接到 DeepSeek API，请检查网络或 API Key 是否正确'})}\n\n"
            yield "data: [DONE]\n\n"
        except httpx.TimeoutException:
            yield f"data: {json.dumps({'error': 'DeepSeek API 请求超时，请稍后重试'})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': f'请求出错: {str(e)}'})}\n\n"
            yield "data: [DONE]\n\n"


def _save_history(doc_id: str, question: str, answer: str):
    """保存对话历史"""
    if doc_id not in chat_histories:
        chat_histories[doc_id] = []
    chat_histories[doc_id].append({"role": "user", "content": question})
    chat_histories[doc_id].append({"role": "assistant", "content": answer})


def get_history(doc_id: str) -> List[dict]:
    """获取对话历史"""
    return chat_histories.get(doc_id, [])


def clear_history(doc_id: str):
    """清除对话历史"""
    if doc_id in chat_histories:
        chat_histories[doc_id] = []
