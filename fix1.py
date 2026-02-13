import os
base = 'F:/skill/phase3'

f = os.path.join(base, 'COLLABORATIVE_EXECUTOR.py')
with open(f, 'r', encoding='utf-8') as file:
    content = file.read()

# 查找并替换
search = '@dataclass\nclass CollaborationResult:'
if search in content:
    print('Found CollaborationResult')
    
# 使用简单字符串替换
content = content.replace(
    'start_time: datetime\n    end_time: datetime = None',
    'end_time: datetime = None\n    start_time: datetime'
)

with open(f, 'w', encoding='utf-8') as file:
    file.write(content)

print('Fixed')
