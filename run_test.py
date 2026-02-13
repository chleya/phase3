import subprocess
import sys

# 修复文件
files_to_fix = [
    'TASK_SCHEDULER.py',
    'VALUE_NEGOTIATION.py',
    'LOCAL_EXECUTOR.py',
    'COLLABORATIVE_EXECUTOR.py',
    'CLOUD_GATEWAY.py',
    'FEEDBACK_AGGREGATOR.py'
]

for f in files_to_fix:
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    new_content = content.replace(
        "sys.path.insert(0, 'F:/skill/phase3')",
        "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))"
    )
    
    if new_content != content:
        with open(f, 'w', encoding='utf-8') as file:
            file.write(new_content)
        print(f'Fixed: {f}')

print('All files fixed. Running test...')

# 运行测试
result = subprocess.run(
    [sys.executable, 'INTEGRATION_TEST.py', '--quick'],
    capture_output=True,
    text=True,
    cwd='F:/skill/phase3'
)

print(result.stdout)
if result.stderr:
    print('STDERR:', result.stderr)
