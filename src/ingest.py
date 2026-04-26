import os
import glob

def load_raw_documents(raw_dir="raw/"):
    """
    读取 raw 目录下的所有文件，统一转换为字符串列表
    """
    documents = []
    
    # 使用 glob 查找 raw 目录下所有文件（包括子目录）
    # recursive=True 允许使用 ** 匹配多层目录
    file_paths = glob.glob(os.path.join(raw_dir, "**/*"), recursive=True)
    
    print(f"🔍 在 {raw_dir} 中发现了 {len(file_paths)} 个文件，正在处理...")

    for path in file_paths:
        # 跳过目录，只处理文件
        if os.path.isdir(path):
            continue

        try:
            # --- 处理 Markdown 或 文本文件 ---
            if path.endswith(".md") or path.endswith(".txt"):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    documents.append({"source": path, "content": content})
                    print(f"✅ 读取成功: {path}")

            # --- 处理 PDF 文件 ---
            elif path.endswith(".pdf"):
                # 动态导入 PyPDF2，确保 ingest 被调用时才加载
                import PyPDF2
                with open(path, "rb") as f: # 注意 PDF 需要 'rb' 二进制读取模式
                    reader = PyPDF2.PdfReader(f)
                    text = ""
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text: # 防止空页报错
                            text += page_text
                    documents.append({"source": path, "content": text})
                    print(f"✅ 读取成功 (PDF): {path}")
            
            else:
                # 忽略不支持的文件格式（如 .jpg, .png）
                print(f"⏭️ 跳过不支持的文件: {path}")

        except Exception as e:
            print(f"❌ 读取失败 {path}: {e}")

    return documents

# --- 测试代码 ---
# 只有直接运行这个文件时，下面的代码才会执行
if __name__ == "__main__":
    docs = load_raw_documents()
    print("-" * 30)
    print(f"总共成功加载了 {len(docs)} 个文档。")
    if docs:
        print("第一个文档的前 100 个字符预览：")
        print(docs[0]['content'][:100])