from pathlib import Path
from urllib.parse import unquote
from flask import Flask, request, render_template, jsonify, Response, stream_with_context, url_for
from deepseek_api import call_deepseek_api, image_generation_status
from image_crawler import crawl_keyword_images, crawl_list_images
from base64_image import save_base64_image

# 创建上传目录
upload_folder = Path('./static/pics/uploads')
upload_folder.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    """根路由"""
    return render_template("index.html")  # 返回html页面


@app.route("/reference", methods=["POST"])
def reference_img():
    """获取参考图路由"""
    if request.method == "POST":
        # 获取用户输入
        request_data = request.json
        user_data = request_data.get('expression', '')
        print("用户请求参考表情：", user_data)
        if user_data == "其他":
            # 如果请求其他表情，随机爬取图片
            img_urls = crawl_list_images()
        else:
            key_pics_folder = Path(f"./static/pics/downloads/{user_data}_pics")
            # 判断请求表情文件夹是否存在，存在则直接获取前10个图片的url
            if key_pics_folder.exists() and key_pics_folder.is_dir():
                all_files = [item for item in key_pics_folder.iterdir() if item.is_file()]
                first_ten_files = all_files[:10]
                img_urls = [str(file_path) for file_path in first_ten_files]
            # 不存在则爬取相应表情图片
            else:
                img_urls = crawl_keyword_images(user_data)
        # 生成相对路径
        for i, img_url in enumerate(img_urls):
            img_urls[i] = img_url.replace('./', '../', 1)
        # 返回参考图片路径
        return jsonify(img_urls)


@app.route("/stream_chat", methods=["POST"])
def stream_chat():
    """DeepSeek流式对话路由"""
    request_data = request.json  # 解析json数据
    session_id = request_data.get('session_id', '')  # 获取会话ID
    user_input = request_data.get('message', '')  # 获取用户消息
    if not session_id or not user_input:
        return Response("Missing session_id or message", status=400, mimetype='text/plain')
    caption_text = request_data.get('caption_text', '')  # 获取配文
    # 处理参考图片
    reference_image = request_data.get('reference_img', '')
    reference_img_url = ''
    if reference_image:
        reference_img_type = reference_image.get('type', '')
        # 如果参考图为url格式，转为相对路径
        if reference_img_type == 'url':
            reference_img_data = reference_image.get('data', '')
            decoded_path = unquote(reference_img_data, encoding='utf-8')
            reference_img_url = Path("./" + decoded_path.split("://")[1].split("/", 1)[1])
        # 如果参考图为文件格式，保存图片数据到上传文件夹中并返回图片路径
        elif reference_img_type == 'file':
            reference_img_data = reference_image.get('data', '')
            reference_img_url = save_base64_image(reference_img_data, upload_folder)
    try:
        print(
            f"收到流式请求，会话ID: {session_id}, 输入: {user_input}, 配文: {caption_text}, 参考图: {reference_img_url}")
        # 调用DeepSeek API
        generator = call_deepseek_api(session_id, user_input, caption_text, reference_img_url)
        # 返回流式数据
        return Response(stream_with_context(generator), mimetype='text/event-stream')
    except Exception as e:
        # 记录错误日志
        app.logger.error(f"API调用失败: {str(e)}")
        # 返回错误响应
        return jsonify({"error": "Internal server error"}), 500


@app.route("/generate_img", methods=["POST"])
def generate_img():
    """获取生成图片路由"""
    session_id = request.json.get('session_id', '')  # 获取请求图片的会话ID
    if not session_id:
        return jsonify({"error": "Missing session_id"}), 400

    status_info = image_generation_status.get(session_id, {})  # 获取状态信息
    status = status_info.get("status", "not_started")  # 获取图片生成状态
    img_url = status_info.get("image_url", "")  # 获取图片url
    for i, url in enumerate(img_url):
        relative_path = url.relative_to('static').as_posix()  # 获取相对路径 "pics/..."
        img_url[i] = url_for('static', filename=str(relative_path))  # 生成 "/static/pics/..."

    if status == "completed":
        # 图片已生成，直接返回结果
        return jsonify({"image_url": img_url})
    elif status == "generating":
        # 正在生成，告诉前端稍后再试
        return jsonify({
            "status": "generating",
            "message": "图片正在生成中，请稍后重试"
        }), 202  # Accepted 状态码
    elif status == "failed":
        # 生成失败
        return jsonify({
            "status": "failed",
            "error": status_info.get("error", "图片生成失败")
        }), 500
    else:
        # 未开始生成或状态未知
        return jsonify({
            "status": "not_started",
            "error": "图片生成尚未开始"
        }), 400


if __name__ == "__main__":
    app.run(debug=True)
