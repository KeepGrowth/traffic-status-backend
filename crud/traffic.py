

from config.mysql_config import get_database
from models.traffic import Traffic, TrafficBase
from typing import Optional, List

from sqlalchemy import select, and_, insert
from sqlalchemy.ext.asyncio import AsyncSession
from schemas.traffic import *


# ------------------------------
# 交通态势CRUD
# ------------------------------

# 新增交通态势信息
async def insert_traffic(traffic_info: TrafficInfo, session: AsyncSession):
    """
    新增交通态势信息
    :param session:数据库会话
    :param traffic_info:交通态势信息对象
    :return:新增后的信息对象(含id)
    """
    db_traffic_info = Traffic(**traffic_info.model_dump())
    session.add(db_traffic_info)
    await session.commit()
    await session.refresh(db_traffic_info)
    return db_traffic_info


# 通过id获取交通态势信息
async def get_traffic_by_id(id: int, session: AsyncSession):
    """
    :param id:
    :param session:
    :return:
    """
    db_traffic_info = await session.get(Traffic, id)
    return db_traffic_info


# 获取指定道路名称的交通态势信息
async def get_traffic_by_road_name(road_name: str, session: AsyncSession):
    """
    :param road_name:
    :param session:
    :return:
    """
    db_traffic_info = await session.execute(select(Traffic)
                                            .where(Traffic.road_name == road_name)
                                            .order_by(Traffic.create_time.desc()))
    return db_traffic_info.scalars()





