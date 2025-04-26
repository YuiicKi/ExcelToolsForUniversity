
import pandas as pd

# 读取第一个文件的H列
df1 = pd.read_excel('/Users/yuii/Downloads/23级人工智能班五一假期离校去向统计表（收集结果）.xlsx', usecols="B")
col1 = df1.iloc[:, 0].dropna().astype(str).str.strip().tolist()

# 读取第二个文件的E列
df2 = pd.read_excel('/Users/yuii/Documents/AAA大学信息/人工智能-34人-教务原始数据.xlsx', usecols="E")
col2 = df2.iloc[:, 0].dropna().astype(str).str.strip().tolist()

# 取差集
missing = [name for name in col2 if name not in col1]

# 输出结果
print("第一个表H列中在第二个表E列没有出现的人有：")
for name in missing:
    print(name)

# 也可以保存到Excel
# pd.DataFrame(missing, columns=["缺失名单"]).to_excel("缺失名单.xlsx", index=False)