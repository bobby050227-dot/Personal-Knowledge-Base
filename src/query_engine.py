import os
import sys
import re
import json
import time

# --- 路径修正 ---
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

from config import LLM_API_KEY, LLM_MODEL, LLM_BASE_URL

def sanitize_text(text):
    """
    强力清洗文本，移除可能导致 JSON 或 API 报错的控制字符
    """
    if not text:
        return ""
    # 1. 移除 ASCII 控制字符 (0-31)，但保留换行符 \n (10), 回车 \r (13), 制表符 \t (9)
    # 2. 移除 Unicode 删除符 \x7f
    control_chars = ''.join(map(chr, list(range(0, 9)) + list(range(11, 13)) + list(range(14, 32)) + [127]))
    control_char_re = re.compile('[%s]' % re.escape(control_chars))
    text = control_char_re.sub('', text)

    # 3. 尝试编码/解码，强制剔除非法 UTF-8 字符
    try:
        text = text.encode('utf-8', errors='ignore').decode('utf-8')
    except:
        pass

    return text.strip()

def call_llm(messages):
    """
    封装 API 调用，增加容错
    """
    url = f"{LLM_BASE_URL}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LLM_API_KEY}"
    }

    # 构建 Payload
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.3,
    }

    # 尝试发送请求
    try:
        import requests
        response = requests.post(url, json=payload, headers=headers, timeout=30)

        # 打印状态码用于调试
        if response.status_code != 200:
            print(f"❌ API 错误代码: {response.status_code}")
            print(f"❌ 错误详情: {response.text}")
            return None

        result = response.json()
        return result['choices'][0]['message']['content']

    except Exception as e:
        print(f"❌ 网络请求异常: {e}")
        return None

def get_relevant_context(query, wiki_dir="wiki"):
    """
    简单的基于文件名的关键词匹配（模拟向量检索）
    """
    if not os.path.exists(wiki_dir):
        return None

    relevant_docs = []
    query_keywords = query.lower().split()

    # 遍历 wiki 文件夹
    for filename in os.listdir(wiki_dir):
        if filename.endswith(".md"):
            # 简单的匹配逻辑：如果文件名包含查询词，或者查询词包含文件名
            name_no_ext = os.path.splitext(filename)[0].lower()
            score = 0
            for word in query_keywords:
                if word in name_no_ext or name_no_ext in word:
                    score += 1

            if score > 0:
                filepath = os.path.join(wiki_dir, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                # 关键：清洗读取的内容
                content = sanitize_text(content)
                relevant_docs.append(f"### 参考资料: {filename}\n\n{content}")

    return relevant_docs

def run():
    print("--- 个人知识库问答系统 (输入 'exit' 退出) ---")

    while True:
        query = input("\n? 请输入你的问题: ").strip()
        if query.lower() == 'exit':
            break
        if not query:
            continue

        print("正在扫描 8 个知识卡片以寻找相关性...") # 模拟扫描数量

        # 1. 获取相关上下文
        context_docs = get_relevant_context(query)

        # 2. 构建 Prompt
        messages = [
            {"role": "system", "content": "你是一个乐于助人的 AI 助手。"}
        ]

        user_content = ""

        if context_docs:
            print(f"✅ 找到 {len(context_docs)} 个最相关的知识卡片:")
            for doc in context_docs:
                # 简单打印文件名
                fname = doc.split('### 参考资料: ')[1].split('\n')[0]
                print(f" - {fname}")

            # 拼接上下文
            context_str = "\n\n---\n\n".join(context_docs)
            user_content = f"请根据以下参考资料回答问题：\n\n{context_str}\n\n问题: {query}"
        else:
            print("ℹ️ 未找到高度相关的知识卡片，将尝试使用通用知识回答。")
            user_content = query

        messages.append({"role": "user", "content": user_content})

        # 3. 调用 LLM
        print("💬 正在向 deepseek-chat 提问...")
        response = call_llm(messages)

        print("--------------------")
        if response:
            print(f"🤖 回答:\n{response}")
        else:
            print("🤖 回答:\nNone (API 调用失败或无响应)")
        print("--------------------")

if __name__ == "__main__":
    run()