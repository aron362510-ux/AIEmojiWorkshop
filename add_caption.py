from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def auto_color(image, start_y, margin):
    """自动选择字体颜色"""
    img = image.convert('L')  # 转换为灰度图
    width, height = img.size
    region = img.crop((margin, start_y, width - margin, height - margin))  # 提取绘制区域
    # 计算绘制区域亮度平均值
    pixels = list(region.getdata())
    brightness_mean = sum(pixels) / len(pixels)
    # 亮度高于150返回黑色，否则返回白色
    return (0, 0, 0) if brightness_mean > 150 else (255, 255, 255)


def draw_multiline_text(image_url, text, font_path, margin=20):
    """自动选择合适的字体大小在图片下方居中绘制多行文字"""
    image_url = Path(image_url)
    if not image_url.exists() or not image_url.is_file():
        # 如果图片不存在则报错
        raise ValueError("image url doesn't exist")
    image = Image.open(image_url)  # 打开图片
    draw = ImageDraw.Draw(image)  # 创建draw对象
    image_width, image_height = image.size  # 获取图片尺寸
    available_height = image_height / 3 - 2 * margin  # 可用高度
    max_font_size = 200  # 最大字号
    min_font_size = 90  # 最小字号
    line_spacing = 1.2  # 可调整行间距系数
    max_line_width = image_width - 2 * margin  # 最大行宽
    # 从最大字号开始寻找合适的字号
    for font_size in range(max_font_size, min_font_size - 1, -10):
        font = ImageFont.truetype(font_path, font_size)  # 获取字体样式
        lines = []  # 分割文本为多行
        current_line = ""  # 当前行
        font_fit = True  # 字号合适标志
        over_flow = False  # 字数溢出标志
        # 依次处理文本中的字符
        for char in text:
            # 如果当前行没有超过最大行宽，则加入字符
            if font.getlength(current_line + char) <= max_line_width:
                current_line += char
            # 否则另起一行，判断是否超过最大高度
            else:
                lines.append(current_line)
                total_height = (len(lines) + 1) * font_size * line_spacing
                # 如果行的总高超过最大高度
                if total_height > available_height:
                    # 如果已经是最小字号，设置字数溢出标志
                    if font_size == min_font_size:
                        while current_line and font.getlength(current_line + "…") > max_line_width:
                            current_line = current_line[:-1]
                        lines[-1] = current_line + "…"
                        over_flow = True
                    # 不是最小字号，字号不合适
                    else:
                        font_fit = False
                    break
                else:
                    current_line = char  # 创建新行

        if not font_fit:
            continue
        if not over_flow:
            lines.append(current_line)  # 没有溢出则加入最后一行
        # 字号合适则使用当前字体绘制文字
        if font_fit:
            # 计算绘制起始位置
            total_height = len(lines) * font_size * line_spacing
            start_y = image_height - total_height - margin
            color = auto_color(image, start_y, margin)  # 获取字体颜色
            # 逐行绘制文本
            for i, line in enumerate(lines):
                line_width = font.getlength(line)
                x = (image_width - line_width) / 2
                y = start_y + i * font_size * line_spacing
                draw.text((x, y), line, font=font, fill=color)
            # 保存图片到对应路径
            img_name = image_url.stem + "_Caption" + image_url.suffix
            save_path = image_url.parent / img_name
            image.save(save_path)
            return save_path  # 返回图片保存路径
