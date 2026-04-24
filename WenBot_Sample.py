import requests
import csv
import time
import logging
from lxml import html
from concurrent.futures import ThreadPoolExecutor, as_completed
import re

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 常量配置
TMDB_BASE_URL = "https://www.themoviedb.org/"
TMDB_TOP_URL_1 = "https://www.themoviedb.org/movie/top-rated"
TMDB_TOP_URL_2 = "https://www.themoviedb.org/discover/movie/items"
CSV_FILENAME = "movies.csv"
CSV_FIELDNAMES = ["电影名称", "年份", "上映时间", "类型", "时长", "评分", "语言", "导演", "作者", "演员", "标语", "简介"]
REQUEST_TIMEOUT = 60
REQUEST_DELAY = 1  # 请求间隔(秒),避免对服务器造成压力
MAX_WORKERS = 5  # 并发线程数
MAX_PAGE = 5 # 获取的总页数

# 请求头
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

# 创建会话,复用连接
session = requests.Session()
session.headers.update(HEADERS)

# 预编译正则表达式,提高性能
RE_HOUR = re.compile(r"(\d+)h")
RE_MINUTE = re.compile(r"(\d+)m")
RE_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
RE_YEAR_PARENS = re.compile(r'[()]')

def safe_extract_text(doc, xpath_expr):
    """安全提取文本内容,避免索引越界"""
    try:
        result = doc.xpath(xpath_expr)
        if result:
            return result[0].strip()
        return ''
    except Exception as e:
        logger.warning(f"提取数据失败: {xpath_expr}, 错误: {e}")
        return ''


def safe_extract_texts(doc, xpath_expr):
    """安全提取多个文本内容"""
    try:
        result = doc.xpath(xpath_expr)
        return [text.strip() for text in result if text.strip()] if result else []
    except Exception as e:
        logger.warning(f"提取数据失败: {xpath_expr}, 错误: {e}")
        return []


# 获取电影时长,转换为分钟数
def get_movie_cost_time(movie_cost_time):
    """将时长字符串(如'2h 15m')转换为分钟数"""
    if not movie_cost_time:
        return 0
    h_res = RE_HOUR.search(movie_cost_time)
    m_res = RE_MINUTE.search(movie_cost_time)
    h = int(h_res.group(1)) if h_res else 0
    m = int(m_res.group(1)) if m_res else 0
    return h * 60 + m


def clean_year(year_str):
    """清理年份字符串,去除括号"""
    if not year_str:
        return ''
    return RE_YEAR_PARENS.sub('', year_str).strip()


def extract_date(date_str):
    """从日期字符串中提取标准日期格式(YYYY-MM-DD)"""
    if not date_str:
        return ''
    match = RE_DATE.search(date_str)
    return match.group() if match else ''


# 获取电影详情
def get_movie_info(url):
    """获取单个电影的详细信息"""
    try:
        # 1.发送请求,获取电影详情数据
        logger.info(f"正在获取电影详情: {url}")
        movie_response = session.get(url, timeout=REQUEST_TIMEOUT)
        movie_response.raise_for_status()  # 检查HTTP错误

        # 2.解析数据,获取电影详情数据
        movie_doc = html.fromstring(movie_response.text)

        # 使用辅助函数安全提取数据
        movie_name = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[1]/h2/a/text()")
        movie_year = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[1]/h2/span/text()")
        movie_date = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[1]/div/span[@class='release']/text()")
        movie_tags = safe_extract_texts(movie_doc, "//*[@id='original_header']/div[2]/section/div[1]/div/span[@class='genres']/a/text()")
        movie_cost_time = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[1]/div/span[@class='runtime']/text()")
        movie_score = safe_extract_text(movie_doc, "//*[@id='consensus_pill']/div/div[1]/div/div/@data-percent")
        movie_language = safe_extract_text(movie_doc, "//*[@id='media_v4']/div/div/div[2]/div/section/div[1]/div/section[1]/p[3]/text()")
        movie_director = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[3]/ol/li[1]/p[1]/a/text()")
        movie_authors = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[3]/ol/li[2]/p[1]/a/text()")
        movie_slogan = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[3]/h3[1]/text()")
        movie_description = safe_extract_text(movie_doc, "//*[@id='original_header']/div[2]/section/div[3]/div/p/text()")
        
        # 提取演员列表,移除最后一个元素(通常是"查看全部"之类的链接)
        movie_actors = safe_extract_texts(movie_doc, "//*[@id='cast_scroller']/ol/li/p/a/text()")
        if len(movie_actors) > 1:
            movie_actors = movie_actors[:-1]  # 使用切片代替pop,不修改原列表

        movie_info = {
            "电影名称": movie_name,
            "年份": clean_year(movie_year),
            "上映时间": extract_date(movie_date),
            "类型": ",".join(movie_tags) if movie_tags else '',
            "时长": get_movie_cost_time(movie_cost_time),
            "评分": movie_score,
            "语言": movie_language,
            "导演": movie_director,
            "作者": movie_authors,
            "演员": ",".join(movie_actors) if movie_actors else '',
            "标语": movie_slogan,
            "简介": movie_description
        }
        
        logger.info(f"成功获取电影: {movie_name}")
        return movie_info

    except requests.exceptions.RequestException as e:
        logger.error(f"请求失败 {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"处理电影数据失败 {url}: {e}")
        return None

# 获取高分电影列表
def get_movie_list():
    """获取高分电影列表的URL"""
    all_movies_urls = []
    try:
        # 1.发送请求,获取高分电影的数据
        logger.info("正在获取高分电影列表...")
        for page_num in range(1, MAX_PAGE + 1):
            if page_num == 1:
                response = session.get(TMDB_TOP_URL_1, timeout=REQUEST_TIMEOUT)
            else:
                response = session.post(TMDB_TOP_URL_2,f"air_date.gte=&air_date.lte=&certification=&certification_country=CN&debug=&first_air_date.gte=&first_air_date.lte=&include_adult=false&include_softcore=false&latest_ceremony.gte=&latest_ceremony.lte=&page={page_num}&primary_release_date.gte=&primary_release_date.lte=&region=&release_date.gte=&release_date.lte=2026-10-13&show_me=everything&sort_by=vote_average.desc&vote_average.gte=0&vote_average.lte=10&vote_count.gte=300&watch_region=CN&with_genres=&with_keywords=&with_networks=&with_origin_country=&with_original_language=&with_watch_monetization_types=&with_watch_providers=&with_release_type=&with_runtime.gte=0&with_runtime.lte=400",
                                        timeout=REQUEST_TIMEOUT)
        # response = session.get(TMDB_TOP_URL_1, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
        
            # 2.解析数据,获取电影列表
            document = html.fromstring(response.text)
            movie_list = document.xpath(f"//*[@id='page_{page_num}']/*/div[@class='media-list-results contents']/div")

            # 3.遍历电影列表,获取电影详情URL
            for movie in movie_list:
                movie_urls = movie.xpath(".//a/@href")
                if movie_urls:
                    movie_url = TMDB_BASE_URL + movie_urls[0]
                    all_movies_urls.append(movie_url)
        logger.info(f"找到 {len(all_movies_urls)} 部电影")
        return all_movies_urls
    
    except requests.exceptions.RequestException as e:
        logger.error(f"获取电影列表失败: {e}")
        return []
    except Exception as e:
        logger.error(f"解析电影列表失败: {e}")
        return []


# 保存电影数据为csv文件
def save_all_movies(all_movies):
    """保存电影数据到CSV文件"""
    if not all_movies:
        logger.warning("没有数据可保存")
        return
    
    try:
        with open(CSV_FILENAME, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES)
            writer.writeheader()
            writer.writerows(all_movies)
        logger.info(f"成功保存 {len(all_movies)} 部电影数据到 {CSV_FILENAME}")
    except Exception as e:
        logger.error(f"保存文件失败: {e}")
        raise


def fetch_single_movie(url):
    """用于并发执行的包装函数"""
    time.sleep(REQUEST_DELAY)  # 添加延迟,避免请求过快
    return get_movie_info(url)


def main():
    """主函数"""
    logger.info("开始爬取电影数据...")
    
    # 获取电影列表
    movie_urls = get_movie_list()
    if not movie_urls:
        logger.error("未获取到电影列表,程序退出")
        return
    
    all_movies = []
    
    # 使用线程池并发获取电影详情
    logger.info(f"开始并发获取 {len(movie_urls)} 部电影的详情...")
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # 提交所有任务
        future_to_url = {executor.submit(fetch_single_movie, url): url for url in movie_urls}
        
        # 收集结果
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                movie_info = future.result()
                if movie_info:  # 只添加成功获取的数据
                    all_movies.append(movie_info)
            except Exception as e:
                logger.error(f"处理电影 {url} 时发生异常: {e}")
    
    logger.info(f"成功获取 {len(all_movies)}/{len(movie_urls)} 部电影数据")
    
    # 保存数据到CSV文件
    if all_movies:
        save_all_movies(all_movies)
    else:
        logger.warning("没有成功获取任何电影数据")
    
    logger.info("爬取完成!")


if __name__ == '__main__':
    main()

