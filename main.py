import os
from datetime import datetime
from utils import word_generate, ai_analyse
import numpy as np
from fastapi.responses import FileResponse
import pandas as pd
from docx.shared import Cm
from fastapi import FastAPI, Depends
from matplotlib import pyplot as plt
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.cors import CORSMiddleware
from starlette.staticfiles import StaticFiles
import seaborn as sns
from config.mysql_config import lifespan, get_database
from crud.traffic import get_traffic_by_road_name
from router import traffic
from schemas.traffic import LatestTrafficInfoResponse

app = FastAPI(lifespan=lifespan)
# 路由注入
app.include_router(traffic.router)
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# 挂载uploads目录为静态文件目录，访问路径为 /images
app.mount("/images", StaticFiles(directory=UPLOAD_DIR), name="images")

# cors跨域中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://859707243.xyz:21357", "https://192.168.1.86:8086"],
    # 允许访问的源，开发允许所有，生产环境需要指定。
    allow_credentials=True,  # 允许携带cookie
    allow_methods=["*"],  # 允许所有请求方法
    allow_headers=["*"],  # 允许所有请求头，token放置的地方。
)
# 定义状态映射，方便后续计算
STATUS_SLOW = "行驶缓慢"
STATUS_FREE = "畅通"
STATUS_BASIC = "基本畅通"  # 假设存在此状态，若没有可忽略

# 确保 matplotlib 支持中文显示 (根据运行环境可能需要调整字体)
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


# 辅助函数：获取连续时间段
def get_continuous_periods(df, start_hour, end_hour, target_status):
    """
    在指定小时范围内，查找连续出现目标状态的时段。
    返回: list of tuples [(start_time, end_time, duration_minutes), ...]
    """
    # 筛选时间范围和状态
    mask_time = (df['create_time'].dt.hour >= start_hour) & (df['create_time'].dt.hour < end_hour)
    # 注意：end_hour 通常是不包含的，例如 10点表示 09:59:59 之前。如果需要包含整点，逻辑需微调。
    # 这里假设数据是分钟级或更细粒度。如果是小时级聚合数据，逻辑类似。

    subset = df[mask_time & (df['description'] == target_status)].copy()

    if subset.empty:
        return []

    periods = []
    if subset.empty:
        return periods

    # 计算时间差，识别断点 (假设数据是连续的，如果缺数可能需要插值或容忍一定间隙)
    # 这里简单假设：如果下一条记录的时间减去上一条 > 阈值(如15分钟)，则视为断开
    # 为了简化，我们假设数据行是连续的时间序列，直接按索引分组可能不够，需按时间差分组
    subset['time_diff'] = subset['create_time'].diff().dt.total_seconds() / 60.0

    # 设定断点阈值 (例如：间隔超过 30 分钟视为非连续)
    gap_threshold = 30
    subset['group_id'] = (subset['time_diff'] > gap_threshold).cumsum()

    for _, group in subset.groupby('group_id'):
        start_t = group['create_time'].min()
        end_t = group['create_time'].max()
        # 持续时间估算：如果是离散点，持续时间 = (末点 - 起点) + 采样间隔
        # 这里简单用 末点 - 起点，如果只有一点，持续时间记为0或一个采样周期
        duration = (end_t - start_t).total_seconds() / 60.0
        if len(group) == 1:
            duration = 0  # 或者设为采样频率，视具体业务定义

        periods.append((start_t, end_t, duration))

    return periods


@app.get("/")
async def root():
    return FileResponse(
        path=r"F:\coreProjects\traffic_data_backend\docx\生成报告_天源路交通态势分析报告_2026-03-16.docx",
        filename=f"生成报告_天源路交通态势分析报告.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


@app.get("/report")
async def get_report(
        db: AsyncSession = Depends(get_database)
):
    """
    获取交通态势分析报告
    :return:
    """
    # 获取综合交通态势信息
    traffic_info = await get_traffic_by_road_name("天源路", db)
    traffic_info = [LatestTrafficInfoResponse.model_validate(item) for item in traffic_info]
    traffic_info_frame = pd.DataFrame([item.model_dump() for item in traffic_info])

    # 取2026-3-16的数据
    traffic_info_frame['create_time'] = pd.to_datetime(traffic_info_frame['create_time'])
    target_date = pd.to_datetime("2026-03-16").date()
    traffic_info_frame = traffic_info_frame[traffic_info_frame['create_time'].dt.date == target_date]

    # 开始计算报告指标
    # 1. 分析周期
    analyse_span = traffic_info_frame['create_time'].unique().tolist()[0].strftime("%Y-%m-%d")
    # 2. 报告生成日期
    report_date = datetime.now().strftime("%Y-%m-%d")
    # 3. 整体运行状况 （取description出现最多的）
    desc_count = traffic_info_frame['description'].value_counts().sort_values(ascending=False)
    comprehensive_status = desc_count.index[0]

    # 4. 日均拥堵指数 (拥堵次数/全部次数)
    aver_blocked = len(traffic_info_frame[traffic_info_frame['description'] == "行驶缓慢"]) / len(traffic_info_frame)

    # ==============================================================================
    # 5. 早高峰时间段（从6点到10点钟找到连续出现行驶缓慢的记录）
    # ==============================================================================
    morning_peaks = get_continuous_periods(traffic_info_frame, 6, 10, STATUS_SLOW)
    morning_peak_span = ", ".join([f"{s.strftime('%H:%M')}-{e.strftime('%H:%M')}({d:.0f}min)" for s, e, d in
                                   morning_peaks]) if morning_peaks else "无显著连续拥堵"

    # ==============================================================================
    # 6. 晚高峰时间段（从18点到22点钟找到连续出现行驶缓慢的记录）
    # ==============================================================================
    evening_peaks = get_continuous_periods(traffic_info_frame, 18, 22, STATUS_SLOW)
    evening_peak_span = ", ".join([f"{s.strftime('%H:%M')}-{e.strftime('%H:%M')}({d:.0f}min)" for s, e, d in
                                   evening_peaks]) if evening_peaks else "无显著连续拥堵"

    # ==============================================================================
    # 7. 晚高峰持续时间比早高峰长多少分钟
    # ==============================================================================
    total_morning_duration = sum([d for _, _, d in morning_peaks])
    total_evening_duration = sum([d for _, _, d in evening_peaks])
    peak_compare = total_evening_duration - total_morning_duration

    # ==============================================================================
    # 8. 严重拥堵时间段，找到行驶缓慢的记录，并计算持续时间和次数
    # ==============================================================================
    # 这里统计全天的
    all_slow_periods = get_continuous_periods(traffic_info_frame, 0, 24, STATUS_SLOW)
    serious_blocked_count = len(all_slow_periods)  # 发生次数
    total_severe_duration = sum([d for _, _, d in all_slow_periods])  # 总持续时间

    # ==============================================================================
    # 9. 数据时间跨度
    # ==============================================================================
    if not traffic_info_frame.empty:
        time_span = traffic_info_frame['create_time'].max() - traffic_info_frame['create_time'].min()
        sample_time_span = time_span.total_seconds() / 3600.0
    else:
        sample_time_span = 0

    # ==============================================================================
    # 10. 有效样本量
    # ==============================================================================
    total_count = len(traffic_info_frame)

    # ==============================================================================
    # 11. 数据完整率
    # ==============================================================================
    sample_completeness = np.round(total_count / (24 * 2), 2)

    # ==============================================================================
    # 12. 平均拥堵率
    # ==============================================================================
    # 拥堵率 = 拥堵样本数 / 总样本数 (前面已计算 aver_blocked，这里复用或重新计算)
    aver_blocked_rate = len(traffic_info_frame[traffic_info_frame[
                                                   'description'] == STATUS_SLOW]) / total_count if total_count > 0 else 0

    # ==============================================================================
    # 13. 平均通行效率
    # ==============================================================================
    # 如果没有速度字段，通常用状态打分法估算：畅通=1.0, 基本畅通=0.7, 行驶缓慢=0.4
    # 映射字典
    efficiency_map = {
        "畅通": 1.0,
        "基本畅通": 0.7,
        "行驶缓慢": 0.4,
        "严重拥堵": 0.2
    }
    # 应用映射，未知状态默认为 0.5
    traffic_info_frame['efficiency_score'] = traffic_info_frame['description'].map(efficiency_map).fillna(0.5)
    avg_efficiency = traffic_info_frame['efficiency_score'].mean()

    # ==============================================================================
    # 14. 畅通时长占比
    # ==============================================================================
    free_count = len(traffic_info_frame[traffic_info_frame['description'] == STATUS_FREE])
    free_ratio = np.round(free_count / total_count if total_count > 0 else 0, 2)

    # ==============================================================================
    # 15. 行驶缓慢时长占比
    # ==============================================================================
    slow_count = len(traffic_info_frame[traffic_info_frame['description'] == STATUS_SLOW])
    slow_ratio = slow_count / total_count if total_count > 0 else 0

    # ==============================================================================
    # 16. 状态分布图（饼图）
    # ==============================================================================
    status_counts = traffic_info_frame['description'].value_counts()
    plt.figure(figsize=(8, 6))
    plt.pie(status_counts.values, labels=status_counts.index, autopct='%1.1f%%', startangle=140)
    plt.title(f'天源路 交通状态分布 ({analyse_span})')
    plt.axis('equal')
    plt.savefig(f'./save_figs/status_distribution.png')
    # plt.show()  # 在实际环境中取消注释以显示

    # ==============================================================================
    # 17. 24小时拥堵率变化曲线
    # ==============================================================================
    # 按小时聚合
    traffic_info_frame['hour'] = traffic_info_frame['create_time'].dt.hour
    hourly_stats = traffic_info_frame.groupby('hour')['description'].apply(
        lambda x: (x == STATUS_SLOW).sum() / len(x)).reset_index(name='congestion_rate')

    plt.figure(figsize=(12, 6))
    plt.plot(hourly_stats['hour'], hourly_stats['congestion_rate'], marker='o', linestyle='-')
    plt.fill_between(hourly_stats['hour'], hourly_stats['congestion_rate'], alpha=0.3)
    plt.xticks(range(24))
    plt.yticks([i / 10 for i in range(11)])
    plt.xlabel('小时')
    plt.ylabel('拥堵率 (行驶缓慢占比)')
    plt.title('24小时拥堵率变化曲线')
    plt.grid(True, axis='y', linestyle='--', alpha=0.7)
    plt.savefig(f'./save_figs/congested_rate_change.png')
    #     plt.show()

    # ==============================================================================
    # 18. 行驶缓慢热力图
    # ==============================================================================
    # 假设数据有日期和时间，如果是单日数据，可以做 小时 vs 分钟 或者 小时 vs 星期 (这里只有一天，做小时分布热力图意义不大，改为展示小时分布的热度)
    # 既然是单日，我们可以做一个简单的 "小时-状态" 热力图，或者如果数据粒度够细，做时间轴热力图
    # 这里演示：将一天分为24小时，颜色深浅代表该小时拥堵程度
    pivot_data = hourly_stats.pivot_table(values='congestion_rate', columns='hour')  # 单行数据
    plt.figure(figsize=(12, 2))
    sns.heatmap(pivot_data, annot=True, fmt='.2f', cmap='YlOrRd', cbar_kws={'label': '拥堵率'})
    plt.title('各小时拥堵率热力图')
    plt.xlabel('小时')
    plt.yticks([])
    plt.savefig(f'./save_figs/congested_rate_heatmap.png')
    #     plt.show()

    # ==============================================================================
    # 19. 行驶缓慢状态柱形图
    # ==============================================================================
    # 统计每个小时出现 "行驶缓慢" 的次数
    hourly_slow_counts = traffic_info_frame[traffic_info_frame['description'] == STATUS_SLOW].groupby(
        'hour').size().reindex(range(24), fill_value=0)

    plt.figure(figsize=(12, 6))
    plt.bar(hourly_slow_counts.index, hourly_slow_counts.values, color='orange', alpha=0.7)
    plt.xlabel('小时')
    plt.ylabel('行驶缓慢出现次数')
    plt.title('分小时行驶缓慢频次统计')
    plt.xticks(range(24))
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    plt.savefig(f'./save_figs/congested_counts.png')
    #     plt.show()

    # ==============================================================================
    # 20. 行驶缓慢状态箱线图
    # ==============================================================================
    # 箱线图通常用于数值分布。对于状态分类数据，箱线图不直接适用。
    # 这里的意图可能是分析：在“行驶缓慢”状态下，某些数值指标（如速度、指数）的分布。
    # 由于原始数据只有 description，我们构造一个虚拟的“拥堵强度”或者如果原数据有 speed/index 列则使用之。
    # 方案：假设有一个隐含的拥堵指数 (0-100)，根据状态赋予随机扰动值来模拟分布，或者如果 dataframe 里有 'index' 列直接用。
    # 检查是否有数值列
    numeric_cols = traffic_info_frame.select_dtypes(include=[np.number]).columns.drop(['efficiency_score', 'hour'],
                                                                                      errors='ignore')

    if len(numeric_cols) > 0:
        # 如果有现成的数值列（如 speed, congestion_index）
        col_to_plot = numeric_cols[0]  # 取第一个数值列
        slow_data = traffic_info_frame[traffic_info_frame['description'] == STATUS_SLOW][col_to_plot]

        plt.figure(figsize=(8, 6))
        plt.boxplot(slow_data.dropna(), labels=['行驶缓慢'])
        plt.ylabel(col_to_plot)
        plt.title(f'行驶缓慢状态下 {col_to_plot} 分布箱线图')
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.savefig(f'./save_figs/congested_rate_boxplot.png')
    else:
        # 如果没有数值列，创建一个基于状态的模拟分数进行演示 (实际报告中应使用真实速度/指数数据)
        # 模拟：行驶缓慢对应分数 20-50
        np.random.seed(42)
        simulated_scores = np.random.uniform(20, 50, size=slow_count)

        plt.figure(figsize=(8, 6))
        plt.boxplot(simulated_scores, labels=['行驶缓慢 (模拟分数)'])
        plt.ylabel('模拟拥堵强度指数')
        plt.title('行驶缓慢状态下的拥堵强度分布 (无原始数值列时的模拟)')
        plt.grid(axis='y', linestyle='--', alpha=0.5)
        plt.savefig(f'./save_figs/{report_date}_天源路行驶缓慢状态下模拟分布箱线图.png')

    # 输出报告
    print(f"--- 天源路交通态势分析报告 ({report_date}) ---")
    print(f"1. 分析周期: {analyse_span}")
    print(f"2. 报告生成日期: {report_date}")
    print(f"3. 整体运行状况: {comprehensive_status}")
    print(f"4. 日均拥堵指数: {aver_blocked:.2%}")
    print(f"5. 早高峰时间段: {morning_peak_span}")
    print(f"6. 晚高峰时间段: {evening_peak_span}")
    print(f"7. 晚高峰比早高峰长: {peak_compare:.1f} 分钟")
    print(f"8. 严重拥堵: 共 {serious_blocked_count} 次")
    print(f"9. 数据时间跨度: {sample_time_span:.2f} 小时")
    print(f"10. 有效样本量: {total_count}")
    print(f"11. 数据完整率: {sample_completeness:.2%}")
    print(f"12. 平均拥堵率: {aver_blocked_rate:.2%}")
    print(f"13. 平均通行效率: {avg_efficiency:.2f} (0-1标度)")
    print(f"14. 畅通时长占比: {free_ratio:.2%}")
    print(f"15. 行驶缓慢时长占比: {slow_ratio:.2%}")
    print("16-20. 图表已生成 (需在绘图环境中查看)")

    # 调佣千问模型进行文本分析，得到回答。
    ai_analyse_indicator = ai_analyse.chat_with_ollama("qwen3:4b", user_prompt=
    f"天源路的平均拥堵率为{aver_blocked_rate}，平均通行效率为{avg_efficiency}，畅通时长占比为{free_ratio}，缓行时长占比为{slow_ratio}")
    # 千问模型分析图片，得到回答。
    ai_analyse_congested_distribution = ai_analyse.analyze_image_with_qwen("./save_figs/status_distribution.png", )
    ai_analyse_congested_rate_change = ai_analyse.analyze_image_with_qwen("./save_figs/congested_rate_change.png")
    ai_analyse_congested_rate_heatmap = ai_analyse.analyze_image_with_qwen("./save_figs/congested_rate_heatmap.png")
    ai_analyse_congested_counts = ai_analyse.analyze_image_with_qwen("./save_figs/congested_counts.png")
    ai_analyse_congested_rate_boxplot = ai_analyse.analyze_image_with_qwen("./save_figs/congested_rate_boxplot.png")

    # 生成报告
    # 1. 定义替换规则
    replacements = {

        # 文本变量
        "{{report_date}}": report_date,
        "{{analyse_span}}": analyse_span,
        "{{comprehensive_status}}": comprehensive_status,
        "{{aver_blocked}}": aver_blocked,
        "{{morning_peak_span}}": morning_peak_span,
        "{{evening_peak_span}}": evening_peak_span,
        "{{peak_compare}}": peak_compare,
        "{{serious_blocked_count}}": serious_blocked_count,
        "{{sample_time_span}}": sample_time_span,
        "{{total_count}}": total_count,
        "{{sample_completeness}}": sample_completeness,
        "{{aver_blocked_rate}}": aver_blocked_rate,
        "{{avg_efficiency}}": avg_efficiency,
        "{{free_ratio}}": free_ratio,
        "{{slow_ratio}}": slow_ratio,

        # AI解读
        "{{ai_analyse_indicator}}": ai_analyse_indicator,
        "{{ai_analyse_congested_distribution}}": ai_analyse_congested_distribution,
        "{{ai_analyse_congested_rate_change}}": ai_analyse_congested_rate_change,
        "{{ai_analyse_congested_rate_heatmap}}": ai_analyse_congested_rate_heatmap,
        "{{ai_analyse_congested_counts}}": ai_analyse_congested_counts,
        "{{ai_analyse_congested_rate_boxplot}}": ai_analyse_congested_rate_boxplot,

        # 图片变量
        "{{status_distribution}}": {
            "type": "image",
            "path": "./save_figs/status_distribution.png",
            "width": Cm(15)
        },
        "{{congested_rate_change}}": {
            "type": "image",
            "path": "./save_figs/congested_rate_change.png",
            "width": Cm(15)
        },
        "{{congested_rate_heatmap}}": {
            "type": "image",
            "path": "./save_figs/congested_rate_heatmap.png",
            "width": Cm(15)
        },
        "{{congested_counts}}": {
            "type": "image",
            "path": "./save_figs/congested_counts.png",
            "width": Cm(6)
        },
        "{{congested_rate_boxplot}}": {
            "type": "image",
            "path": "./save_figs/congested_rate_boxplot.png",
            "width": Cm(6)
        }
    }
    output_path = word_generate.generate_dynamic_report(
        template_path="./模版.docx",
        output_path=fr"./docx/生成报告_天源路交通态势分析报告_{analyse_span}.docx",
        replacements=replacements,
        default_image_width=Cm(14),
    )

    return FileResponse(
        path=output_path,
        filename=f"生成报告_天源路交通态势分析报告_{analyse_span}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="localhost", port=9999)
