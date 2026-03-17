from sqlalchemy import func, Date, DateTime, String, Integer, ForeignKey, Column, SmallInteger, Float, Text
from typing import Optional

from sqlalchemy.orm import relationship

from config.mysql_config import Base, mapped_column, Mapped
from datetime import date, datetime


# 交通态势基类
class TrafficBase(Base):
    __abstract__ = True
    create_time: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="创建时间")
    update_time: Mapped[datetime] = mapped_column(DateTime, default=func.now(), comment="更新时间")


# 交通综合态势类-某线路
class Traffic(TrafficBase):
    __tablename__ = "traffic_info"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    road_name: Mapped[str] = mapped_column(String(255), comment="线路名称")
    acode: Mapped[str] = mapped_column(String(255), comment="编码")
    description: Mapped[str] = mapped_column(String(255), comment="路况综述")
    expedite: Mapped[float] = mapped_column(Float, comment="畅通所占百分比")
    congested: Mapped[float] = mapped_column(Float, comment="缓行所占百分比")
    blocked: Mapped[float] = mapped_column(Float, comment="拥堵所占百分比")
    unknown: Mapped[float] = mapped_column(Float, comment="未知路段所占百分比")
    status: Mapped[int] = mapped_column(SmallInteger, comment="路况,0：未知;1：畅通;2：缓行;3：拥堵")
    road_desc: Mapped[str] = mapped_column(String(255), comment="道路描述")
    type: Mapped[int] = mapped_column(SmallInteger, comment="请求类型，0:制定线路查询;1：圆形区域查询;2：矩形区域查询")


# 线路信息类-某线路
class Roads(TrafficBase):
    __tablename__ = "roads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    line_id: Mapped[int] = mapped_column(Integer, ForeignKey("traffic_info.id"), nullable=False, comment="线路ID")
    name: Mapped[str] = mapped_column(String(255), comment="道路名称")
    status: Mapped[int] = mapped_column(SmallInteger, comment="路况,0：未知;1：畅通;2：缓行;3：拥堵")
    direction: Mapped[str] = mapped_column(String(255), comment="方向描述")
    angle: Mapped[float] = mapped_column(Float, comment="车行角度，判断道路正反向使用。")
    lcodes: Mapped[str] = mapped_column(String(255), comment="负值表示反方向")
    speed: Mapped[float] = mapped_column(Float, comment="平均速度")
    polyline: Mapped[str] = mapped_column(Text, comment="道路经纬度坐标")
