import random

# 赛博朋克色系
cyberpunk_vivid_colors = [
    "#00F3FF",  # 青色霓虹 (Cyan Neon) - 核心主色，代表数据流
    "#FF00FF",  # 品红激光 (Magenta Laser) - 强烈对比，代表危险或激情
    "#FFFF00",  # 警示黄 (Hazard Yellow) - 高亮警告，工业感
    "#39FF14",  # 荧光绿 (Neon Green) - 黑客终端，放射性光泽
    "#FF2A00",  # 炽热橙红 (Blazing Orange-Red) - 能量过载，爆炸感
    "#BD00FF",  # 电光紫 (Electric Purple) - 神秘，全息投影边缘
    "#00FF9F",  # 春绿 (Spring Green) - 清新但刺眼的生物科技色
    "#FFD700",  # 铬金 (Chrome Gold) - 奢华与腐败的结合
    "#FF0055",  # 玫瑰红 (Rose Red) - 赛博都市的夜生活色调
    "#0080FF",  # 钴蓝 (Cobalt Blue) - 深邃但明亮的科技蓝

    # --- 补充的渐变与故障色 (Gradients & Glitch Accents) ---
    "#FF4D00",  # 烈焰橙 (Fire Orange) - 高温警告
    "#CCFF00",  # 酸 lime (Acid Lime) - 极度刺眼的酸性色彩
    "#9D00FF",  # 深紫罗兰 (Deep Violet) - 阴影中的发光体
    "#00FFCC",  # 绿松石霓虹 (Turquoise Neon) - 冷却液光泽
    "#FF1493",  # 深粉红 (Deep Pink) - 强烈的视觉冲击
    "#7FFF00",  # 查特酒绿 (Chartreuse) - 故障艺术的常用色
    "#FF3131",  # 信号红 (Signal Red) - 紧急制动
    "#4DC9FF",  # 冰蓝 (Ice Blue) - 冷光管
    "#FFAA00",  # 琥珀光 (Amber Glow) - 复古未来主义灯光
    "#E60073"  # 亮洋红 (Bright Magenta) - 终极强调色
]


def get_random_cyberpunk_color():
    """随机选择一个赛博朋克暗夜颜色"""
    return random.choice(cyberpunk_vivid_colors)


if __name__ == "__main__":
    selected_color = get_random_cyberpunk_color()
    print(f"随机选中的赛博朋克暗夜颜色: {selected_color}")
