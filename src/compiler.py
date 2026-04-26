import os
import json
import requests
import re

# 导入配置和通用的 LLM 调用函数
# 注意：确保 config.py 和 compiler.py 在同一目录下，或者调整路径
try:
    from config import LLM_API_KEY, LLM_MODEL, LLM_BASE_URL
except ImportError:
    print("❌ 错误：未找到 config.py，请确保文件在同一目录下。")
    sys.exit(1)

def call_llm(messages):
    """
    通用的 LLM 调用函数（适配 DeepSeek/OpenAI 格式）
    """
    url = f"{LLM_BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LLM_API_KEY}"
    }
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.3, 
        # 注意：如果你的模型不支持强制 JSON 模式，可能需要去掉 response_format
        "response_format": { "type": "json_object" } 
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status() 
        result = response.json()
        return result['choices'][0]['message']['content']
    except Exception as e:
        print(f"❌ API 调用失败: {e}")
        return None

def smart_truncate(text, max_len):
    """
    智能截断函数
    防止在截断字符串时把多字节字符（如中文汉字）切成两半，导致乱码。
    """
    if len(text) <= max_len:
        return text
    
    # 尝试直接切片
    truncated = text[:max_len]
    
    # 检查切片后的字符串是否能正确编码为 UTF-8
    # 如果最后一个字符被切了一半，encode() 会失败
    try:
        truncated.encode('utf-8')
        return truncated
    except UnicodeEncodeError:
        # 如果失败，递归地去掉最后一个字符，直到编码正常
        return smart_truncate(text, max_len - 1)

def compile_knowledge(documents):
    """
    将原始文档编译成结构化 Wiki
    """
    print("🚀 开始编译知识库...")
    
    # 1. 准备数据
    full_content = "\n\n---分割线---\n\n".join([doc['content'] for doc in documents])
    
    # 2. 智能截断 (修复了之前的硬截断 bug)
    MAX_TOKENS_DEMO = 30000
    if len(full_content) > MAX_TOKENS_DEMO:
        print(f"⚠️ 内容较长，已自动智能截取前 {MAX_TOKENS_DEMO} 字符进行演示...")
        full_content = smart_truncate(full_content, MAX_TOKENS_DEMO)

    # 3. 构建 Prompt
    system_prompt = "你是一个专业的知识图谱构建专家。你的任务是将原始资料整理成结构化的 Markdown 知识库。"
    
    user_prompt = f"""
    请阅读以下原始资料：
    ---
    {full_content}
    ---
    
    任务要求：
    1. **提取核心概念**：找出资料中最重要的概念、实体或主题。
    2. **结构化输出**：为每个概念生成一段清晰的解释，使用 Markdown 格式。
    3. **双向链接**：如果概念之间有联系，请使用 [[概念名]] 的语法进行链接。
    4. **JSON 格式**：请严格返回一个 JSON 对象。
       - Key 是概念名称（作为文件名）。
       - Value 是该概念的 Markdown 内容。
    
    示例输出格式：
    {{
        "人工智能": "# 人工智能\\n人工智能是...",
        "机器学习": "# 机器学习\\n机器学习是...，与 [[人工智能]] 密切相关。"
    }}
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    # 4. 调用 LLM
    print("💬 正在向 DeepSeek 提问，请稍候（可能需要几秒到几十秒）...")
    response_text = call_llm(messages)
    
    if not response_text:
        print("❌ 编译失败：未收到 API 响应。")
        return

    # 5. 解析并写入文件
    try:
        # 清理可能存在的 Markdown 代码块标记 (```json ... ```)
        clean_json = response_text.replace("```json", "").replace("```", "").strip()
        files = json.loads(clean_json)
        
        # 确保 wiki 目录存在
        os.makedirs("wiki", exist_ok=True)
        
        print(f"📂 正在生成 {len(files)} 个知识卡片...")
        for filename, content in files.items():
            # 清理文件名中的非法字符 (Windows 不允许 \ / : * ? " < > |)
            safe_filename = re.sub(r'[\\/*?:"<>|]', "_", filename)
            file_path = os.path.join("wiki", f"{safe_filename}.md")
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
        
        print("✅ 编译完成！请查看 wiki/ 文件夹。")
        
    except json.JSONDecodeError as e:
        print(f"❌ 解析失败：AI 返回的格式不是标准的 JSON。错误信息: {e}")
        print("原始返回内容预览:", response_text[:200]) 

# --- 测试入口 ---
if __name__ == "__main__":
    # 尝试导入 ingest 模块来加载数据
    try:
        from ingest import load_raw_documents
    except ImportError:
        print("❌ 错误：未找到 ingest.py，无法加载原始文档。")
        sys.exit(1)

    docs = load_raw_documents()
    if docs:
        compile_knowledge(docs)