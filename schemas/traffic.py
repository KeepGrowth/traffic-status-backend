# ------------------------------
# Pydantic 模型-数据校验
# ------------------------------
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class TrafficInfo(BaseModel):
    """
    交通态势基本信息。
    """
    id: Optional[int] = Field(None)
    description: Optional[str] = Field(None, comment="路况综述")
    expedite: Optional[float] = Field(None, comment="畅通所占百分比")
    congested: Optional[float] = Field(None, comment="缓行所占百分比")
    blocked: Optional[float] = Field(None, comment="拥堵所占百分比")
    unknown: Optional[float] = Field(None, comment="未知路段所占百分比")
    status: Optional[int] = Field(None, comment="路况,0：未知;1：畅通;2：缓行;3：拥堵")
    road_desc: Optional[str] = Field(None, comment="道路描述", alias="roadDesc")
    type: Optional[int] = Field(None, comment="请求类型，0:制定线路查询;1：圆形区域查询;2：矩形区域查询")
    create_time: Optional[datetime] = Field(None, comment="创建时间")

    # 定义序列化规则：当转为 dict/json 时，自动执行此函数-格式化时间
    @field_serializer('create_time')
    def serialize_create_time(self, value: Optional[datetime]) -> Optional[str]:
        if value is None:
            return None
        # 在这里进行格式化
        return value.strftime("%Y-%m-%d %H:%M:%S")

    model_config = ConfigDict(
        populate_by_name=True,  # alias 、字段名兼容
        from_attributes=True  # 允许从ORM对象属性中取值
    )


# 交通态势道路信息
class Road(BaseModel):
    """
    交通态势道路信息。
    """
    id: Optional[int] = Field(None)
    line_id: Optional[int] = Field(None, alias="lineId")
    status: Optional[int] = Field(None)
    direction: Optional[str] = Field(None)
    angle: Optional[float] = Field(None)
    lcodes: Optional[str] = Field(None)
    speed: Optional[int] = Field(None)
    polyline: Optional[str] = Field(None)
    create_time: Optional[datetime] = Field(None, comment="创建时间", alias="createTime")

    # 定义序列化规则：当转为 dict/json 时，自动执行此函数-格式化时间
    @field_serializer('create_time')
    def serialize_create_time(self, value: Optional[datetime]) -> Optional[str]:
        if value is None:
            return None
        # 在这里进行格式化
        return value.strftime("%Y-%m-%d %H:%M:%S")

    model_config = ConfigDict(
        populate_by_name=True,  # alias 、字段名兼容
        from_attributes=True  # 允许从ORM对象属性中取值
    )


# 最新交通态势信息响应
class LatestTrafficInfoResponse(TrafficInfo):
    """
    最新交通态势信息响应。
    """
    model_config = ConfigDict(
        populate_by_name=True,  # alias 、字段名兼容
        from_attributes=True  # 允许从ORM对象属性中取值
    )
