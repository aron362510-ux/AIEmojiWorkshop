import re
import threading
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import AIMessage, HumanMessage
from kolors_api import call_kolors_api

chatLLM = ChatOpenAI(
    api_key="sk-6fafbaeaa61a4dfaa53825473586b92f",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",  # 这里申请的url为阿里云百炼平台，在实验中根据自己申请平台的不同替换此处内容
    model="deepseek-r1",
    temperature=0.3,  # 降低随机性确保格式稳定
    max_tokens=150,  # 限制输出长度
    streaming=True  # 确保流式输出
    # other params...
)

# 全局变量存储对话历史
conversation_histories = {}
# 存储每个会话的图片生成状态和结果
# {session_id: {"status": "pending"/"generating"/"completed", "image_url": ""}}
image_generation_status = {}


def extract_prompt(text):
    """从文本中提取仅包含英文字符的图片提示词"""
    # 尝试严格匹配 prompt:"..." 格式，仅匹配英文字符
    strict_match = re.search(r'prompt:\s*"([a-zA-Z0-9\s\.,!?;:\'\"\-]+)"', text, re.IGNORECASE)
    if strict_match:
        return strict_match.group(1).strip()
    # 尝试匹配没有引号的格式，仅匹配英文字符
    loose_match = re.search(r'prompt:\s*([a-zA-Z0-9\s\.,!?;:\'\"\-]+)', text, re.IGNORECASE)
    if loose_match:
        return loose_match.group(1).strip()
    # 尝试匹配双引号之间的内容，仅匹配英文字符
    quote_match = re.search(r'"([a-zA-Z0-9\s\.,!?;:\'\"\-]+)"', text)
    if quote_match:
        return quote_match.group(1).strip()
    # 如果上述匹配都失败，则返回空字符串
    return ""


def async_generate_image(session_id, prompt, caption_text, reference_img_url):
    """后台异步生成图片"""
    try:
        # 更新状态为生成中
        image_generation_status[session_id] = {
            "status": "generating",
            "image_url": ""
        }
        # 调用Kolors API生成图片
        image_url = call_kolors_api(prompt, caption_text, reference_img_url)
        # 更新状态为已完成
        image_generation_status[session_id] = {
            "status": "completed",
            "image_url": image_url
        }
        print(f"图片生成完成: {image_url}")
    except Exception as e:
        # 更新状态为失败
        image_generation_status[session_id] = {
            "status": "failed",
            "error": str(e)
        }


def call_deepseek_api(session_id, user_input, caption_text, reference_img_url):
    """使用会话管理机制流式调用DeepSeek API"""
    # 获取或初始化对话历史
    if session_id not in conversation_histories:
        conversation_histories[session_id] = []
    history = conversation_histories[session_id]
    # 添加用户新消息到历史
    history.append(HumanMessage(content=user_input))
    # 系统提示词
    SYSTEM_PROMPT = """
    你是一个专业的日常表情包生成助手，请根据用户输入的关键词，分析用户的需求，生成一段明确的具体的可用于AI生成表情包图片的提示词。请严格遵守：
    1. 输出必须是严格格式：prompt:"英文提示词"
    2. 提示词需包含表情包元素：表情、形象、动作、风格等
    3. 只返回表情包提示词，不要任何解释、前缀或额外文本
    4. 提示词应为详细英文描述，包含视觉元素和风格

    示例正确输出：
    prompt:"a crying cat with big tears, holding a broken heart, cartoon style, white background"
    """
    # 构建带历史记录的提示消息
    messages = [
        ("system", SYSTEM_PROMPT),
        *[(msg.type, msg.content) for msg in history]
    ]
    # 创建动态提示模板
    dynamic_prompt = ChatPromptTemplate.from_messages(messages)
    chain = dynamic_prompt | chatLLM

    def generate():
        """生成器函数，以SSE格式返回数据"""
        full_response = ""
        # 获取流式传输完整响应
        for chunk in chain.stream({}):
            content_chunk = chunk.content
            if content_chunk:
                full_response += content_chunk  # 保存完整响应
                print(content_chunk, end='', flush=True)  # 打印相应内容
                lines = content_chunk.split('\n')  # 处理换行符：拆分内容并逐行发送
                sse_data = ''.join(f'data: {line}\n' for line in lines)  # 以SSE格式发送每行数据
                yield sse_data + '\n'  # 以空行结束消息
        print('\n', end='', flush=True)
        history.append(AIMessage(content=full_response))  # 将完整AI回复添加到历史记录
        conversation_histories[session_id] = history  # 保存更新后的历史记录
        img_prompt = extract_prompt(full_response)  # 提取图片提示词
        # 如果提取到图片提示词
        if img_prompt:
            # 通知前端提示词已生成
            yield "event: prompt_ready\ndata: true\n\n"
            # 设置初始状态
            image_generation_status[session_id] = {
                "status": "pending",  # 等待生成
                "image_url": ""
            }
            # 异步启动图片生成函数
            threading.Thread(
                target=async_generate_image,
                args=(session_id, img_prompt, caption_text, reference_img_url)
            ).start()
        else:
            # 通知前端这是普通对话
            yield "event: prompt_ready\ndata: false\n\n"

        # 发送结束标志
        yield "event: end\ndata: END\n\n"

    return generate()
