"""
AIEmojiWorkshop - 完整表情包生成流水线
DeepSeek (提示词) + Pollinations.ai (图片生成) + Pillow (配文)
"""
import re
import requests
import time
from pathlib import Path
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from add_caption import draw_multiline_text


class EmojiGenerator:
    """AI表情包生成器"""

    def __init__(self):
        # DeepSeek (Alibaba Bailian)
        self.llm = ChatOpenAI(
            api_key="sk-6fafbaeaa61a4dfaa53825473586b92f",
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model="deepseek-r1",
            temperature=0.3,
            max_tokens=200,
            streaming=False
        )
        self.system_prompt = """你是一个专业的日常表情包生成助手，请根据用户输入的关键词，分析用户的需求，生成一段明确的具体的可用于AI生成表情包图片的提示词。请严格遵守：
1. 输出必须是严格格式：prompt:"英文提示词"
2. 提示词需包含表情包元素：表情、形象、动作、风格等
3. 只返回表情包提示词，不要任何解释、前缀或额外文本
4. 提示词应为详细英文描述，包含视觉元素和风格

示例正确输出：
prompt:"a crying cat with big tears, holding a broken heart, cartoon style, white background"
"""

    def generate_prompt(self, user_input):
        """用 DeepSeek 生成英文图片提示词"""
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            ("human", user_input),
        ])
        chain = prompt_template | self.llm
        response = chain.invoke({})
        content = response.content.strip()

        # 提取 prompt:"..." 中的内容
        match = re.search(r'prompt:\s*"([^"]+)"', content)
        if match:
            return match.group(1).strip()
        # 尝试其他格式
        match = re.search(r'prompt:\s*([a-zA-Z0-9\s\.,!?;:\'\"\-]+)', content)
        if match:
            return match.group(1).strip()
        # 返回原始内容
        return content

    def generate_image(self, english_prompt):
        """用 Pollinations.ai 生成图片 (免费, 无需API Key)"""
        encoded = requests.utils.quote(english_prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true"

        resp = requests.get(url, timeout=120)
        if resp.status_code != 200 or 'image' not in resp.headers.get('Content-Type', ''):
            raise ValueError(f"Image generation failed: {resp.status_code}")

        return resp.content

    def save_images(self, image_data, caption_text=None):
        """保存图片，可选添加配文"""
        fold_name = datetime.now().strftime('%Y%m%d%H%M%S')
        save_dir = Path(f'./static/pics/generate/{fold_name}')
        save_dir.mkdir(parents=True, exist_ok=True)

        # 保存原图
        original_path = save_dir / 'output1.png'
        with open(original_path, 'wb') as f:
            f.write(image_data)

        result_paths = [str(original_path)]

        # 添加配文
        if caption_text:
            try:
                captioned_path = draw_multiline_text(
                    str(original_path),
                    caption_text,
                    "simhei.ttf",
                    margin=20
                )
                result_paths.append(str(captioned_path))
            except Exception as e:
                print(f"  Warning: caption failed - {e}")

        return result_paths

    def run(self, user_input, caption_text=None):
        """完整生成流程"""
        print("=" * 60)
        print(f"User input: {user_input}")
        if caption_text:
            print(f"Caption: {caption_text}")
        print("=" * 60)

        # Step 1: Generate prompt
        print("\n[1/3] Generating English prompt via DeepSeek...")
        prompt = self.generate_prompt(user_input)
        print(f"  Prompt: {prompt}")

        # Step 2: Generate image
        print("\n[2/3] Generating image via Pollinations.ai...")
        image_data = self.generate_image(prompt)
        print(f"  Image size: {len(image_data)/1024:.1f} KB")

        # Step 3: Save (with optional caption)
        print("\n[3/3] Saving images...")
        paths = self.save_images(image_data, caption_text)
        for p in paths:
            print(f"  Saved: {p}")

        return paths


if __name__ == "__main__":
    gen = EmojiGenerator()

    # 测试1: 开心小猫
    print("\n\n>>> TEST 1: Happy Cat Emoji")
    paths = gen.run(
        user_input="一只开心的小猫，点头动作，卡通风格，简单表情包",
        caption_text="开心喵~"
    )

    # 测试2: 伤心小狗
    print("\n\n>>> TEST 2: Sad Dog Emoji")
    paths2 = gen.run(
        user_input="一只伤心的小狗，眼泪汪汪，卡通风格，表情包",
        caption_text="伤心汪..."
    )

    print("\n\n" + "=" * 60)
    print("Generation complete!")
    print("=" * 60)
