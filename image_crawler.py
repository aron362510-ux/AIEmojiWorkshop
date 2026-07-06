import time
import re
import random
from pathlib import Path
from urllib.parse import urljoin  # 处理网页地址拼接
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent  # 生成请求头

# 配置项（按需修改）
page_num = 1  # 爬取页数
obj_url = 'https://www.doutub.com'  # 目标网站
# 伪装成浏览器访问
ua = UserAgent()
headers = {
    'User-Agent': ua.random
}


def download_images(image_url, path):
    """下载爬取图片到指定路径"""
    # 伪装浏览器完整请求头headers
    complete_headers = {
        'authority': 'qn.doutub.com',
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'zh-CN,zh;q=0.9',
        'cache-control': 'no-cache',
        'pragma': 'no-cache',
        'referer': 'https://www.doutub.com/',
        'sec-ch-ua': '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'image',
        'sec-fetch-mode': 'no-cors',
        'sec-fetch-site': 'cross-site',
        'user-agent': ua.random
    }
    # 使用会话保持机制
    session = requests.Session()
    response = session.get(
        image_url,
        headers=complete_headers,
        timeout=15
    )
    # 保存图片
    with open(path, 'wb') as f:
        f.write(response.content)


def crawl_keyword_images(keyword, url_pattern=obj_url):
    """爬取关键词图片"""
    result_list = []
    for page in range(page_num):
        # 动态生成URL（应对分页）
        current_url = f"{url_pattern}/search/{keyword}/{page + 1}"
        response = requests.get(current_url, headers=headers, timeout=10)
        if response.status_code != 200:
            raise ValueError(f"Failed to get key page{page}", response.status_code)

        soup = BeautifulSoup(response.text, 'html.parser')  # 使用BeautifulSoup解析静态页面
        img_tags = soup.find_all('img', {'data-src': re.compile(r'\.jpg|\.png|\.gif|\.jpeg')})  # 抓取延迟加载图片
        img_urls = [tag['data-src'] if tag.has_attr('data-src') else tag['src'] for tag in img_tags]  # 提取图片url
        samples = random.sample(list(enumerate(img_urls)), min(10, len(img_urls)))  # 随机抽取10张图片
        # 下载逻辑
        for idx, url in samples:
            if not url.startswith('http'):  # 处理相对路径
                url = urljoin(current_url, url)
            try:
                save_path = Path(f'./static/pics/downloads/{keyword}_pics')
                save_path.mkdir(parents=True, exist_ok=True)  # 自动创建文件夹
                download_images(url, f'{save_path}/{page + 1}_{idx + 1}.gif')  # 将图片下载到指定位置
                result_list.append(f'{save_path}/{page + 1}_{idx + 1}.gif')  # 将保存地址添加到结果
                time.sleep(0.1)  # 礼貌爬取防封IP
            except Exception as e:
                print(f"❌ 下载失败：{str(e)}")
    return result_list


def crawl_list_images(url_pattern=obj_url):
    """爬取列表中的随机图片"""
    result_list = []
    page = random.randint(1, 59)  # 产生随机页面
    save_path = Path(f'./static/pics/downloads/list_pics/{page}')
    # 如果页面文件夹存在，则直接返回前10张图片的路径
    if save_path.exists() and save_path.is_dir():
        all_files = [item for item in save_path.iterdir() if item.is_file()]
        first_ten_files = all_files[:10]
        result_list = [str(file_path) for file_path in first_ten_files]
        print(result_list)
        return result_list
    current_url = f'{url_pattern}/img_lists/new/{page}'  # 爬取页面的url
    response = requests.get(current_url, headers=headers, timeout=10)
    if response.status_code != 200:
        raise ValueError(f"Failed to get list page{page}", response.status_code)

    soup = BeautifulSoup(response.text, 'html.parser')  # 静态页面解析
    img_tags = soup.find_all('img', {'data-src': re.compile(r'\.jpg|\.png|\.gif|\.jpeg')})  # 抓取延迟加载图片
    img_urls = [(tag['data-src'] + '?imageView2/0/w/222/h/224') if tag.has_attr('data-src') else (
            tag['src'] + '?imageView2/0/w/222/h/224') for tag in img_tags]  # 提取图片url
    samples = random.sample(list(enumerate(img_urls)), min(10, len(img_urls)))  # 随机抽取10张图片
    # 下载逻辑
    for idx, url in samples:
        if not url.startswith('http'):  # 处理相对路径
            url = urljoin(current_url, url)
        try:
            save_path.mkdir(parents=True, exist_ok=True)  # 自动创建保存文件夹
            download_images(url, f'{save_path}/{idx + 1}.gif')  # 下载图片至指定位置
            result_list.append(f'{save_path}/{idx + 1}.gif')  # 将图片保存路径添加到结果
            time.sleep(0.1)  # 礼貌爬取防封IP
        except Exception as e:
            print(f"❌ 下载失败：{str(e)}")
    return result_list