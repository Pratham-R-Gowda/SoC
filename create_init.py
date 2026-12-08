import os
init_path = r"D:\AINOC\agent\_\_init__.py"
os.makedirs(os.path.dirname(init_path), exist_ok=True)
with open(init_path, 'w') as f:
    pass
print(f"Created {init_path}")