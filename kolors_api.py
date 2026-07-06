import json
from datetime import datetime
from pathlib import Path
import requests
from base64_image import encode_base64_image
from add_caption import draw_multiline_text

# 参数设置
url = "https://api.siliconflow.cn/v1/images/generations"  # 硅基流动平台URL
promptText = "I am so happy"  # 默认提示词
batchSize = 1  # 每次生成图片的数量
# API调用参数
payload = {
    "model": "Kwai-Kolors/Kolors",
    "prompt": promptText,
    "image_size": "1024x1024",
    "batch_size": batchSize,
    "num_inference_steps": 50,
    "guidance_scale": 8.0,
    # "seed": 123,
    # "negative_prompt": "<string>",
    # "image": "data:image/webp;base64, XXX"
}
# 请求头
headers = {
    "Authorization": "Bearer sk-huuflxgtyqqicfboymsesmvrdsebchpuxydbfrhmufwnntyn",
    "Content-Type": "application/json"
}


def get_generate_img(image_list):
    """保存生成的图片"""
    img_urls = []
    fold_name = datetime.now().strftime('%Y%m%d%H%M%S')  # 唯一文件夹名
    save_directory = Path(f'./static/pics/generate/{fold_name}')
    save_directory.mkdir(parents=True, exist_ok=True)  # 自动创建保存路径
    for i in range(batchSize):
        image_url = image_list[i].get("url", '')  # 获取url字段
        if not image_url:
            continue
        # 替换HTML标签和转义字符
        image_url = image_url.replace(
            "<url id=\"cui5etcbcdrlgi6h9hk0\" type=\"url\" status=\"failed\" title=\"\" wc=\"0\">", "").replace(
            "</url>", "").replace("\u0026", "&")
        image_response = requests.get(image_url, timeout=10)  # 发送GET请求下载图片
        # 如果响应状态不是200
        if image_response.status_code != 200:
            print(f"Failed to download {i}th image. Status code: {image_response.status_code}")
            continue
        # 提取文件拓展名
        filename = image_url.split("/")[-1].split("?")[0]
        extension = filename.split(".")[-1] if "." in filename else None
        filename = f'output{i + 1}.{extension}'
        save_path = save_directory / filename  # 定义保存路径
        # 保存图片
        with open(save_path, "wb") as file:
            file.write(image_response.content)
        img_urls.append(save_path)  # 将图片路径添加到返回结果

    return img_urls


def call_kolors_api(prompt_text, caption_text='', reference_image=''):
    """调用Kolors API生成图片"""
    payload["prompt"] = prompt_text
    if reference_image:
        base64_image = encode_base64_image(reference_image)  # 将图片编码为base64数据
        payload["image"] = base64_image  # 添加image字段
    response = requests.request("POST", url, json=payload, headers=headers)  # 发送POST请求
    # 如果响应状态不是200则报错
    if response.status_code != 200:
        raise ValueError(f"Failed to generate images. Status code: {response.status_code}. Error: {response.content}")
    try:
        response_data = response.json()  # 解析json数据
        images = response_data.get("images", [])  # 获取生成图片地址列表
        if not images:
            raise ValueError("No images in response.")
        image_urls = get_generate_img(images)  # 保存生成的图片
        if not image_urls:
            raise ValueError("Failed to get generated images")
        if caption_text:
            # 如果要求配文，则给每张图片绘制相应文字
            for i, img_url in enumerate(image_urls):
                image_urls[i] = draw_multiline_text(
                    img_url,
                    caption_text,
                    "simhei.ttf",
                    margin=20
                )  # 更新图片路径
            print("配文添加完毕。")

        return image_urls
    except json.JSONDecodeError:
        print("Failed to parse response as JSON.")
    except ValueError as e:
        print(f"ValueError: {e}")
