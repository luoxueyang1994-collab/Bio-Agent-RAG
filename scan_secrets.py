import os

def scan_for_secrets(start_path):
    # 定义我们要抓捕的敏感关键词
    dangerous_keywords = [
        "sk-",              # API Key 常见开头
        "DASHSCOPE_API_KEY",
        "TOKEN =",          # 赋值语句
        "TOKEN=",
        "password",
        "db_admin",
        "api_key"
    ]

    # 定义要忽略的文件夹 (避免扫描虚拟环境和git文件)
    ignore_dirs = {'.git', '__pycache__', 'venv', '.idea', '.vscode', 'build', 'dist'}
    # 定义要忽略的文件类型
    ignore_extensions = {'.pyc', '.png', '.jpg', '.pdf', '.csv'}

    print(f"🕵️‍♂️ 正在扫描目录: {start_path} ...\n")
    found_issues = False

    for root, dirs, files in os.walk(start_path):
        # 修改 dirs 列表以跳过忽略的文件夹
        dirs[:] = [d for d in dirs if d not in ignore_dirs]

        for file in files:
            # 跳过忽略的扩展名
            if any(file.endswith(ext) for ext in ignore_extensions):
                continue
            
            # 跳过扫描脚本自己
            if file == "scan_secrets.py":
                continue

            file_path = os.path.join(root, file)
            
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    for line_num, line in enumerate(f, 1):
                        line_content = line.strip()
                        # 检查每一个关键词
                        for keyword in dangerous_keywords:
                            if keyword in line_content:
                                # 排除掉注释行或者 os.getenv 的行（简单的排除逻辑）
                                if "os.getenv" in line_content or line_content.startswith("#"):
                                    continue
                                
                                # 如果关键词后面紧跟着引号，极大概率是硬编码
                                # 这里做一个宽泛的提示
                                print(f"⚠️ [发现可疑] 文件: {file} (第 {line_num} 行)")
                                print(f"   内容: {line_content[:100]}...") # 只显示前100字符
                                print("-" * 40)
                                found_issues = True
            except Exception as e:
                print(f"❌ 无法读取文件 {file}: {e}")

    if not found_issues:
        print("\n✅ 扫描完成：未发现明显的硬编码 Key 或 密码。")
    else:
        print("\n🛑 扫描完成：请检查上述警告，修改后再上传！")

if __name__ == "__main__":
    # 扫描当前文件夹
    scan_for_secrets(".")