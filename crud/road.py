from config.mysql_config import get_database
from models.traffic import Roads
from typing import Optional, List

from sqlalchemy import select, and_, insert
from sqlalchemy.ext.asyncio import AsyncSession
from schemas.traffic import *


# 根据指定道路名称获取数据列表
async def get_roads_by_name(name: str, session: AsyncSession):
    """
    根据指定道路名称获取数据列表
    :param name:
    :param session:
    :return:
    """
    db_roads = await session.execute(select(Roads)
                                     .where(Roads.name == name)
                                     .order_by(Roads.create_time.asc()))
    return db_roads.scalars()
