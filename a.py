
import re

def parse_time_range(time_str: str):
    cleaned = re.sub(r'[^\d～\-]', '', time_str)  # 数字と「～」以外を削除
    numbers = re.findall(r'\d+', cleaned)
    return [int(n) for n in numbers]

# 使用例
time_str = "600秒～1,800秒"
print(parse_time_range(time_str))  # 出力: [600, 1800]
