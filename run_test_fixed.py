import os
import sys

BASE = 'F:/skill/phase3'

files = ['TASK_SCHEDULER.py', 'VALUE_NEGOTIATION.py', 'LOCAL_EXECUTOR.py', 
         'COLLABORATIVE_EXECUTOR.py', 'CLOUD_GATEWAY.py', 'FEEDBACK_AGGREGATOR.py']

for f in files:
    path = os.path.join(BASE, f)
    with open(path, 'r', encoding='utf-8') as file:
        content = file.read()
    
    old = "sys.path.insert(0, 'F:/skill/phase3')"
    new = "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))"
    
    if old in content:
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content.replace(old, new))
        print(f'Fixed: {f}')

print('All paths fixed. Running test...')

os.chdir(BASE)
os.system(f'{sys.executable} INTEGRATION_TEST.py --quick')
