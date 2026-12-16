from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Address Component API")

SAMPLE_RECORDS = [
    {"zipCode": "244", "city": "新北市", "district": "林口區"},
    {"zipCode": "220", "city": "新北市", "district": "板橋區"},
    {"zipCode": "241", "city": "新北市", "district": "三重區"},
    {"zipCode": "105", "city": "臺北市", "district": "松山區"},
    {"zipCode": "110", "city": "臺北市", "district": "信義區"},
    {"zipCode": "106", "city": "臺北市", "district": "大安區"},
]


@app.get("/api/address-data")
def get_address_data():
    return {
        "version": "sample-v1",
        "records": SAMPLE_RECORDS,
    }


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def read_index():
    return FileResponse("static/index.html")