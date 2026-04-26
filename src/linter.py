import os
import re
import glob

def lint_knowledge_base(wiki_dir="wiki/"):
    """
    检查知识库的健康状况：
    1. 死链：文中提到了 [[页面]]，但该页面不存在。
    2. 孤立页面：该页面存在，但没有任何其他页面链接到它。
    """
    issues = []
    all_pages = set()
    # 使用字典存储链接来源，方便知道是谁引用了死链
    all_links = {} 
    
    print(f"🔍 正在扫描 {wiki_dir} 目录...")

    # 1. 扫描所有文件和链接
    # 获取所有 .md 文件的绝对路径
    md_files = glob.glob(os.path.join(wiki_dir, "**/*.md"), recursive=True)
    
    if not md_files:
        print("⚠️ 知识库为空，请先运行 compiler.py")
        return []

    for md_file in md_files:
        # 记录页面名 (去掉路径和后缀)
        # 例如: wiki/AI.md -> AI
        page_name = os.path.splitext(os.path.basename(md_file))[0]
        all_pages.add(page_name)
        
        # 读取内容找链接
        try:
            with open(md_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            # 正则匹配 [[链接名]]
            # 注意：这里只提取双括号内的内容
            links = re.findall(r'\[\[(.*?)\]\]', content)
            
            # 记录链接关系：链接名 -> [来源文件1, 来源文件2]
            for link in links:
                if link not in all_links:
                    all_links[link] = []
                all_links[link].append(page_name)
                
        except Exception as e:
            print(f"读取文件出错: {md_file}, {e}")

    # 2. 检查死链 (Broken Links)
    # 集合运算：所有被引用的链接 - 实际存在的页面 = 死链
    linked_items = set(all_links.keys())
    dead_links = linked_items - all_pages
    
    if dead_links:
        issues.append(f"❌ 发现 {len(dead_links)} 个死链: {dead_links}")
        for dl in dead_links:
            print(f"   💔 '{dl}' 不存在，但在以下文件中被引用: {all_links[dl]}")
    else:
        print("✅ 没有发现死链。")

    # 3. 检查孤立页面 (Orphan Pages)
    # 逻辑：在 all_pages 中，但不在 all_links 中（也不在 all_pages 自身中，排除自己连自己的情况稍微复杂点，这里简化处理）
    # 注意：通常首页或者索引页是孤立的，这很正常。
    orphan_pages = all_pages - linked_items
    
    # 如果你有很多页面，打印所有孤立页面会很吵，这里只提示数量
    if orphan_pages:
        # 过滤掉一些常见的允许孤立的页面，比如 "Home" 或 "Index" (可选)
        # safe_pages = {"Home", "Index"}
        # real_orphans = orphan_pages - safe_pages
        
        issues.append(f"ℹ️ 发现 {len(orphan_pages)} 个孤立页面 (未被任何文件引用): {orphan_pages}")
        # 如果想看具体是哪些，可以取消下面的注释
        # print(f"   👻 孤立页面: {orphan_pages}")

    return issues

# --- 测试入口 ---
if __name__ == "__main__":
    problems = lint_knowledge_base()
    if not problems:
        print("\n🎉 知识库健康检查通过！一切完美。")
    else:
        print("\n⚠️ 检查完成，发现以下潜在问题：")
        for p in problems:
            print(f"- {p}")