import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, status
from matplotlib import pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
import seaborn as sns
from config.mysql_config import *
from utils.response import *
from crud.traffic import *
from crud.road import *
from utils.color import get_random_cyberpunk_color


# 创建路由
router = APIRouter(
    prefix="/api/traffic",
    tags=["交通态势接口"],
    responses={404: {"description": "未找到"}},
)


@router.get("/latest")
async def get_traffic_info(
        db: AsyncSession = Depends(get_database)
):
    """
    获取最新的天源路交通态势。
    :return:
    """
    traffic_info = await get_traffic_by_road_name("天源路", db)
    res_data = LatestTrafficInfoResponse.model_validate(traffic_info.first())
    return success_response(message="获取成功", data=res_data)


@router.get("/list")
async def get_traffic_list(
        db: AsyncSession = Depends(get_database)
):
    """
    获取指定线路，指定指标的所有的交通态势信息。
    :return:
    """
    # 获取综合态势信息
    traffic_info_list = await get_traffic_by_road_name("天源路", db)
    traffic_info_list = [LatestTrafficInfoResponse.model_validate(item) for item in traffic_info_list]
    traffic_info_list_frame = pd.DataFrame([item.model_dump() for item in traffic_info_list])

    desc_count = traffic_info_list_frame['description'].value_counts()
    print(desc_count)

    # 获取具体道路态势信息
    road_info_list = await get_roads_by_name("天源路", db)
    road_info_list = [Road.model_validate(item) for item in road_info_list]
    road_info_list_frame = pd.DataFrame([item.model_dump() for item in road_info_list])

    # 返回数据
    res = [
        {
            "name": "畅通比",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": traffic_info_list_frame['create_time'].tolist(),
                "data": traffic_info_list_frame['expedite'].to_list()
            }
        },
        {
            "name": "缓行比",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": traffic_info_list_frame['create_time'].tolist(),
                "data": traffic_info_list_frame['congested'].to_list()
            }
        },
        {
            "name": "拥堵比",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": traffic_info_list_frame['create_time'].tolist(),
                "data": traffic_info_list_frame['blocked'].to_list()
            }
        },
        {
            "name": "未知道路比",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": traffic_info_list_frame['create_time'].tolist(),
                "data": traffic_info_list_frame['unknown'].to_list()

            }
        },
        {
            "name": "从广汕立交桥到京珠高速出入口",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": road_info_list_frame[road_info_list_frame['direction'] == "从广汕立交桥到京珠高速出入口"][
                    'create_time'].tolist(),
                "data": road_info_list_frame[road_info_list_frame['direction'] == "从广汕立交桥到京珠高速出入口"][
                    'speed'].to_list()
            }
        },
        {
            "name": "京珠高速出入口附近",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": road_info_list_frame[road_info_list_frame['direction'] == "京珠高速出入口附近"][
                    'create_time'].tolist(),
                "data": road_info_list_frame[road_info_list_frame['direction'] == "京珠高速出入口附近"][
                    'speed'].to_list()
            }
        },
        {
            "name": "从京珠高速出入口到广汕立交桥",
            "color": get_random_cyberpunk_color(),
            "data": {
                "datetime": road_info_list_frame[road_info_list_frame['direction'] == "从京珠高速出入口到广汕立交桥"][
                    'create_time'].tolist(),
                "data": road_info_list_frame[road_info_list_frame['direction'] == "从京珠高速出入口到广汕立交桥"][
                    'speed'].tolist()
            }
        },
        {
            "name": "出现情况计数",
            "color": get_random_cyberpunk_color(),
            "data": {
                "x_axis": desc_count.index.tolist(),
                "data": desc_count.tolist()
            }

        }

    ]
    return success_response(message="获取成功", data=res)



