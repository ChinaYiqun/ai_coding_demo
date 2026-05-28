import os

def count_total_characters():
    # 获取当前脚本所在的文件夹（根目录）
    root_dir = os.getcwd()
    total_chars = 0
    file_count = 0

    print(f"📂 开始扫描目录：{root_dir}")
    print("=" * 80)

    # 递归遍历所有文件夹和文件
    for dir_path, _, file_names in os.walk(root_dir):
        for file_name in file_names:
            file_path = os.path.join(dir_path, file_name)

            try:
                # 以文本模式读取文件，跳过二进制文件，忽略编码错误
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    char_num = len(content)

                # 累计总数
                total_chars += char_num
                file_count += 1

                # 【动态实时日志】打印当前文件信息
                print(f"✅ 处理文件：{file_path}")
                print(f"   字符数：{char_num:,} | 累计总字符：{total_chars:,} | 已处理文件：{file_count}")
                print("-" * 80)

            # 跳过无法读取的文件（权限、二进制文件等）
            except (PermissionError, IsADirectoryError, Exception):
                print(f"❌ 跳过文件：{file_path}（非文本/无权限）")
                continue

    # 最终统计结果
    print("\n" + "=" * 80)
    print(f"🏁 扫描完成！")
    print(f"📄 总处理文件数：{file_count}")
    print(f"🔢 总字符数量：{total_chars:,}")
    print("=" * 80)

if __name__ == "__main__":
    count_total_characters()