import csv
# #newline设置换行规则
# with open("csv_data/01.csv", "w", encoding="utf-8",newline="") as f:
#     writer = csv.DictWriter(f, fieldnames=["姓名","年龄","性别","爱好"])
#     writer.writeheader()
#     writer.writerow({"姓名":"张三","年龄":18,"性别":"男","爱好":"football"})
#     writer.writerow({"姓名":"王五","年龄":19,"性别":"女","爱好":"basketball"})
#     writer.writerow({"姓名":"赵六","年龄":20,"性别":"男","爱好":"swimming"})
#     writer.writerow({"姓名":"孙七","年龄":21,"性别":"女","爱好":"running"})
#
# with open("csv_data/01.csv", "r", encoding="utf-8") as f:
#     reader = csv.DictReader(f)
#     for row in reader:
#         print(row)