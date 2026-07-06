from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import re

app = FastAPI()

assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class Asset(BaseModel):
    serial_number: str
    model: str
    stock_available: int
    status: str


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int


@app.post("/assets")
def create_asset(asset: Asset):
    for a in assets:
        if a["serial_number"] == asset.serial_number:
            raise HTTPException(
                status_code=400,
                detail="Mã serial đã tồn tại"
            )
    if len(asset.model) < 2 or len(asset.model) > 255:
        raise HTTPException(
            status_code=400,
            detail="Model phải từ 2 đến 255 ký tự"
        )
    if asset.stock_available < 0:
        raise HTTPException(
            status_code=400,
            detail="Số lượng tồn kho phải lớn hơn hoặc bằng 0"
        )
    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(
            status_code=400,
            detail="Trạng thái không hợp lệ"
        )
    new_asset = {
        "id": len(assets) + 1,
        "serial_number": asset.serial_number,
        "model": asset.model,
        "stock_available": asset.stock_available,
        "status": asset.status
    }
    assets.append(new_asset)
    return new_asset

@app.get("/assets")
def get_assets(keyword: Optional[str] = None,status: Optional[str] = None,min_stock: Optional[int] = None):
    result = assets
    if keyword:
        result = [a for a in result if keyword.lower() in a["serial_number"].lower() or keyword.lower() in a["model"].lower()]
    if status:
        result = [
            a for a in result
            if a["status"] == status
        ]
    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]
    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            return asset
    raise HTTPException(status_code=404,detail="Không tìm thấy tài sản")

@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):
    for i in range(len(assets)):
        if assets[i]["id"] == asset_id:
            for a in assets:
                if a["serial_number"] == asset.serial_number and a["id"] != asset_id:
                    raise HTTPException(status_code=400,detail="Mã serial đã tồn tại")
            if len(asset.model) < 2 or len(asset.model) > 255:
                raise HTTPException(status_code=400,detail="Model phải từ 2 đến 255 ký tự")
            if asset.stock_available < 0:
                raise HTTPException(status_code=400,detail="Số lượng tồn kho phải lớn hơn hoặc bằng 0")
            if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
                raise HTTPException(status_code=400,detail="Trạng thái không hợp lệ")
            assets[i] = {
                "id": asset_id,
                "serial_number": asset.serial_number,
                "model": asset.model,
                "stock_available": asset.stock_available,
                "status": asset.status
            }
            return assets[i]
    raise HTTPException(status_code=404,detail="Không tìm thấy tài sản")

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            assets.remove(asset)
            return {"message": "Đã xóa tài sản"}
    raise HTTPException(status_code=404,detail="Không tìm thấy tài sản")

@app.post("/allocations")
def create_allocation(allocation: Allocation):
    asset = None
    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break
    if asset is None:
        raise HTTPException(status_code=404,detail="Không tìm thấy tài sản")
    if asset["status"] != "READY":
        raise HTTPException(status_code=400,detail="Thiết bị không ở trạng thái sẵn sàng")
    if allocation.allocated_quantity <= 0:
        raise HTTPException(status_code=400,detail="Số lượng cấp phát phải lớn hơn 0")
    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(status_code=400,detail="Số lượng tồn kho không đủ")
    if "@" not in allocation.employee_email or "." not in allocation.employee_email:
        raise HTTPException(status_code=400,detail="Email không đúng định dạng")
    if allocation.duration_months < 1 or allocation.duration_months > 12:
        raise HTTPException(status_code=400,detail="Thời gian mượn phải từ 1 đến 12 tháng")
    asset["stock_available"] -= allocation.allocated_quantity
    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"
    new_allocation = {
        "id": len(allocations) + 1,
        "asset_id": allocation.asset_id,
        "employee_email": allocation.employee_email,
        "allocated_quantity": allocation.allocated_quantity,
        "start_date": allocation.start_date,
        "duration_months": allocation.duration_months
    }
    allocations.append(new_allocation)
    return new_allocation

@app.get("/allocations")
def get_allocations():
    return allocations