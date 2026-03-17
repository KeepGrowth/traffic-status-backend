import base64

from openai import OpenAI

# 初始化客户端
client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


def chat_with_ollama(model_name: str, user_prompt: str):
    """
    文本问答。
    :param model_name:
    :param user_prompt:
    :return:
    """
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                # AI角色提示词
                {"role": "system",
                 "content": "作为一名优秀且专业的交通工程师，你将分析我给你的交通核心指标，含拥堵指数、通行效率、各状态时长占比，总结运行特征，给出一些交通分析可能存在的问题或可以优化的点，200字左右"},
                {"role": "user", "content": user_prompt}
            ],
            stream=False
        )

        # 获取回复内容
        content = response.choices[0].message.content
        return content

    except Exception as e:
        return f"发生错误: {e}"


def analyze_image_with_qwen(image_path, model_name="qwen3-vl:4b"):
    """
    图片问答。
    :param image_path:
    :param model_name:
    :return:
    """
    # 1. 读取并编码图片
    with open(image_path, "rb") as f:
        base64_image = base64.b64encode(f.read()).decode('utf-8')

    # 确定图片格式 (简单判断后缀)
    suffix = image_path.split('.')[-1].lower()
    if suffix not in ['jpg', 'jpeg', 'png', 'webp']:
        suffix = 'jpeg'  # 默认

    image_url = f"data:image/{suffix};base64,{base64_image}"

    try:
        # 2. 发送请求
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "你是一名出色且专业的交通工程师，善于从各个角度解读图表，请根据这张图片的内容，深度分析图表所呈现的交通信息,200字左右，不需要markdown格式。"},
                        {"type": "image_url", "image_url": {"url": image_url}}
                    ]
                }
            ],
            max_tokens=1024
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"调用失败: {e}"


if __name__ == "__main__":
    # model = "qwen3:4b"
    # prompt = "天源路的平均拥堵率为0.125，平均通行效率为0.74，畅通时长占比为0.27，缓行时长占比为0.125"
    #
    # print(f"正在调用本地模型 {model} ...")
    # result = chat_with_ollama(model, prompt)
    # print("-" * 30)
    # print(result)
    # print("-" * 30)

    img_file = "../save_figs/congested_counts.png"  # 替换为你的图片
    # 如果 pull 失败，请改为 "qwen2.5-vl:7b" 或 "llava"
    model_to_use = "qwen3-vl:4b"

    print(f"正在使用 {model_to_use} 识别图片...")
    result = analyze_image_with_qwen(img_file, model_to_use)
    print(result)
