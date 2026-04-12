from lxml import html
import requests


#定义url
target_url = "https://www.tiobe.com/tiobe-index/"


#发送请求
response = requests.get(target_url)

#输出到控制台
docment = html.fromstring(response.text)
# print(response.text)

#解析数据
#解析表头
th_list = docment.xpath("//table[@id='top20']/thead/tr/th/text()")
print(th_list)

#解析表格中的数据
tr_list = docment.xpath("//table[@id='top20']/tbody/tr")
for tr in tr_list:
    #获取每行数据
    td_list = tr.xpath("./td/text()")
    print(td_list)
