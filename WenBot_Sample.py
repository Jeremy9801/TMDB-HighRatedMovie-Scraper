import requests
import csv
from lxml import html


# 常量
TMDB_BASE_URL = "https://www.themoviedb.org/"
TMDB_TOP_URL = "https://www.themoviedb.org/movie/top-rated"

#获取电影详情
def get_movie_info(url):
    # 1.发送请求,获取电影详情数据
    movie_response = requests.get(url,timeout=60)

    # 2.解析数据,获取电影详情数据
    movie_doc= html.fromstring(movie_response.text)
    # 电影名称
    movie_name = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[1]/h2/a/text()") #电影名
    movie_years = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[1]/h2/span/text()") #年份
    movie_dates = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[1]/div/span[2]/text()") #上映时间
    movie_tags = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[1]/div/span[3]/a/text()") #类型
    movie_cost_time = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[1]/div/span[4]/text()") #时长
    movie_score = movie_doc.xpath("//*[@id='consensus_pill']/div/div[1]/div/div/@data-percent") #评分
    movie_language = movie_doc.xpath("//*[@id='media_v4']/div/div/div[2]/div/section/div[1]/div/section[1]/p[3]/text()") #语言
    movie_director = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[3]/ol/li[1]/p[1]/a/text()") #导演
    movie_authors = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[3]/ol/li[2]/p[1]/a/text()") #作者
    movie_solgans = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[3]/h3[1]/text()") #标语
    movie_description = movie_doc.xpath("//*[@id='original_header']/div[2]/section/div[3]/div/p/text()") #简介
    # movie_actors = movie_doc.xpath("//*[@id='cast_scroller']/ol/li/p/text()")
    movie_actors = movie_doc.xpath("//*[@id='cast_scroller']/ol/li/p/a/text()") #演员
    # print(movie_actors)
    if movie_actors:
        movie_actors.pop()
    movie_info = {
        "电影名称": movie_name[0].strip() if movie_name else '',
        "年份": movie_years[0].strip() if movie_years else '',
        "上映时间": movie_dates[0].strip() if movie_dates else '',
        "类型": ",".join(movie_tags) if movie_tags else '',
        "时长": movie_cost_time[0].strip() if movie_cost_time else '',
        "评分": movie_score[0].strip() if movie_score else '',
        "语言": movie_language[0].strip() if movie_language else '',
        "导演": movie_director[0].strip() if movie_director else '',
        "作者": movie_authors[0].strip() if movie_authors else '',
        "演员": ",".join(movie_actors) if movie_actors else '',
        "标语": movie_solgans[0].strip() if movie_solgans else '',
        "简介": movie_description[0].strip() if movie_description else ''
    }
    print(movie_info)
    return movie_info



    # 3.返回电影详情

#获取高分电影列表
def get_movie_list():
    # 1.发送请求,获取高分电影的数据
    response = requests.get(TMDB_TOP_URL,timeout=60)
    # 2.解析数据,获取电影列表
    document = html.fromstring(response.text)
    movie_list = document.xpath("//*[@id='page_1']/*/div[@class='media-list-results contents']/div")

    # 3.遍历电影列表,获取电影详情
    all_movies_urls = []
    for movie in movie_list:
        movie_urls = movie.xpath(".//a/@href")
        if movie_urls:
            movie_url = TMDB_BASE_URL + movie_urls[0]
            all_movies_urls.append(movie_url)
            # print(movie_url)
    return all_movies_urls


# 保存电影数据为csv文件
def save_all_movies(all_movies):
    with open("movies.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["电影名称", "年份", "上映时间", "类型", "时长", "评分", "语言", "导演", "作者","演员", "标语", "简介"])
        writer.writeheader()
        writer.writerows(all_movies)


def main():
    all_movies = []
    for url in get_movie_list():
        mobie_info = get_movie_info(url)
        all_movies.append(mobie_info)

    #4 .保存数据,保存为csv文件
    save_all_movies(all_movies)

if __name__ == '__main__':
    main()

