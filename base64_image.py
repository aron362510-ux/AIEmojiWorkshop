from datetime import datetime
import base64
import re
from pathlib import Path


def save_base64_image(base64_data, upload_folder):
    """
    将 Base64 编码的图片保存到指定目录，文件名格式为 upload_时间戳.扩展名

    参数:
    base64_data (str): Base64 图片数据（格式为 "data:image/类型;base64, 内容"）
    upload_folder (Path): 保存图片的目标文件夹路径

    返回:
    Path: 保存后的图片文件路径
    """
    # 提取图片类型和 Base64 内容
    match = re.match(r'data:image/([^;]+);base64,(.*)', base64_data)
    if not match:
        raise ValueError("无效的 Base64 图片格式")

    ext, data = match.groups()
    # 转换常见图片类型的扩展名
    ext = {'jpeg': 'jpg'}.get(ext, ext)

    # 生成文件名（格式：upload_年月日_时分秒.扩展名）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = Path(f"upload_{timestamp}.{ext}")
    file_path = upload_folder / filename
    print(file_path)

    # 解码并保存图片
    with open(file_path, 'wb') as f:
        f.write(base64.b64decode(data))

    return file_path


def encode_base64_image(file_path):
    """将图片文件编码为 Base64 字符串（带 MIME 类型前缀）"""
    with open(file_path, 'rb') as f:
        encoded = base64.b64encode(f.read()).decode('utf-8')
    # 根据文件扩展名确定 MIME 类型
    ext = file_path.suffix.lower()
    mime_type = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
    }.get(ext, 'image/jpeg')  # 默认使用 jpeg 类型
    return f"data:{mime_type};base64, {encoded}"
