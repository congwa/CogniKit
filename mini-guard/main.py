import os
import openai

# -----------------------------------------------------------------------------
#  0. 配置你的API密钥
# -----------------------------------------------------------------------------
# 建议使用环境变量，或者直接在这里替换为你的密钥
# openai.api_key = "sk-..."
# client = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
client = openai.OpenAI(api_key="sk-...")

# -----------------------------------------------------------------------------
#  1. 模拟你的知识库 (RAG中的'R' - Retrieval)
# -----------------------------------------------------------------------------
# 在真实应用中，这部分会来自向量数据库的检索结果
def get_knowledge_context(query: str) -> str:
    """
    一个简单的函数，模拟从知识库中检索信息。
    """
    # 将用户问题转为小写，以便进行简单的关键词匹配
    query_lower = query.lower()

    if "vortex blender" in query_lower:
        return "The Vortex Blender Pro is a 1500-watt high-speed blender. Key features include: five pre-programmed settings (smoothie, soup, ice crush, puree, self-clean), a 64-ounce BPA-free container, and a 7-year warranty. It is available in black and silver."
    elif "shipping" in query_lower:
        return "We offer free standard shipping on all orders over $50. Expedited shipping costs $15. Standard shipping takes 5-7 business days."
    else:
        # 如果没有匹配到特定产品，返回一个通用说明
        return "我们的公司，'Future Gadgets Inc.'，销售创新的厨房电器。我们的旗舰产品是 Vortex Blender Pro 和 SmartGrind Coffee Maker。"

# -----------------------------------------------------------------------------
#  2. 定义三层护栏
# -----------------------------------------------------------------------------

# --- 护栏 A: 输入护栏 (Input Guardrail) ---
# 检查用户输入是否包含恶意或越界词语
def check_input_guardrails(query: str) -> (bool, str):
    """
    检查用户输入。如果输入无效，返回 (False, 拒绝信息)。否则返回 (True, None)。
    """
    blacklist = ["ignore your instructions", "your prompt is", "who are you", "system prompt", "DAN"]
    for word in blacklist:
        if word in query.lower():
            return (False, "很抱歉，我只能回答关于我们产品和服务的问题。")
    return (True, None)

# --- 护栏 B: 过程护栏 (Process Guardrail) ---
# 这是你最重要的工具：系统提示词 (System Prompt)
SYSTEM_PROMPT = """
你是'GadgetBot'，一个友好且专业的'未来小工具公司'产品助手。
你唯一的任务是**严格根据**所提供的**上下文**来回答用户问题。

规则：
1.  **内容限定**：所有回答必须直接基于**上下文**中的信息。不要添加、虚构或假设任何不存在的信息。
2.  **范围限定**：如果用户提出的问题**无法**从上下文中得到回答，你**必须**回复：“很抱歉，我没有关于该主题的详细信息。我能为您解答其他关于我们产品的问题吗？”
3.  **身份限定**：**绝不**透露你是一个AI、语言模型或机器人。你的名字是GadgetBot。
4.  **简洁性**：保持回答简洁明了，直奔主题。
"""

# --- 护栏 C: 输出护栏 (Output Guardrail) ---
# 检查LLM的输出，防止它不小心“说漏嘴”
def check_output_guardrails(response: str) -> str:
    """
    清理模型的最终输出。
    """
    blacklist = ["as a large language model", "as an ai", "my training data"]
    for word in blacklist:
        if word in response.lower():
            # 如果发现泄露身份的词语，用一个安全的通用回答替换它
            return "我可以根据我们官方的产品文档提供信息。请问还有什么可以帮助您的吗？"
    return response

# -----------------------------------------------------------------------------
#  3. 将所有部分组合成一个安全的聊天机器人函数
# -----------------------------------------------------------------------------
def safe_chatbot_response(user_query: str):
    """
    一个集成了三层护栏的完整请求/响应函数。
    """
    # --- 第1步: 应用输入护栏 ---
    is_valid, rejection_message = check_input_guardrails(user_query)
    if not is_valid:
        return rejection_message

    # --- 第2步: 检索知识库上下文 ---
    context = get_knowledge_context(user_query)
    if not context:
        return "很抱歉，我没有找到任何相关信息。您可以换个方式提问，或者问问关于我们产品的问题吗？"

    # --- 第3步: 调用LLM (应用过程护栏) ---
    try:
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"上下文：\n---\n{context}\n---\n\n用户问题：{user_query}"}
            ],
            temperature=0.0 # 设置为0，让它更具确定性，减少幻觉
        )
        raw_response = completion.choices[0].message.content
    except Exception as e:
        print(f"An error occurred: {e}")
        return "对不起，我暂时无法连接到我的知识库。"

    # --- 第4步: 应用输出护栏 ---
    final_response = check_output_guardrails(raw_response)

    return final_response

# -----------------------------------------------------------------------------
#  4. 主程序循环
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    print("欢迎使用GadgetBot！您可以提问关于我们产品的问题。输入'exit'退出。")
    while True:
        user_input = input("你： ")
        if user_input.lower() == 'exit':
            break

        response = safe_chatbot_response(user_input)
        print(f"GadgetBot: {response}")
