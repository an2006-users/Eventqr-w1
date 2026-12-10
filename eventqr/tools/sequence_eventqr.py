import os
import urllib.request


# ----------------------------------------------------------------------
# HÀM TẢI ẢNH SƠ ĐỒ TỪ SERVER KROKI
# ----------------------------------------------------------------------

def download_diagram(puml_code: str, output_filename: str):

    url = "https://kroki.io/plantuml/png"

    req = urllib.request.Request(
        url,
        data=puml_code.encode("utf-8"),
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36"
        },
        method="POST"
    )

    try:
        print(f"Đang tạo sơ đồ: {output_filename} ...")

        with urllib.request.urlopen(req) as response:
            with open(output_filename, "wb") as f:
                f.write(response.read())

        print(f"✓ Đã lưu file: {os.path.abspath(output_filename)}\n")

    except Exception as e:
        print(f"❌ Lỗi khi tải sơ đồ {output_filename}: {e}\n")


# ----------------------------------------------------------------------
# 1. SEQUENCE DIAGRAM
# NGHIỆP VỤ: CHECK-IN BẰNG MÃ QR TẠI CỔNG
# ----------------------------------------------------------------------

puml_checkin = r"""
@startuml

title BIỂU ĐỒ TUẦN TỰ - CHECK-IN BẰNG MÃ QR

hide footbox

actor "Nhân viên\ncheck-in" as NV
boundary "Trang check-in\n(camera)" as UI
boundary "API Gateway\n(HTTP API)" as API
control "Lambda\ncheckin" as FN
entity "Secrets Manager\n(hmac-key)" as SM
database "DynamoDB\nBlocklist" as BL
database "DynamoDB\nTickets" as TK


' ==================================================
' QUÉT MÃ QR
' ==================================================

NV -> UI : Quét mã QR của người tham dự
UI -> API : POST /checkin {qrPayload, gateId}
API -> FN : Gọi Lambda (proxy integration)
FN -> FN : Tách ticketId, eventId, exp, kid


' ==================================================
' XÁC MINH CHỮ KÝ HMAC
' ==================================================

FN -> SM : GetSecretValue (theo kid)
SM --> FN : Khóa HMAC
FN -> FN : Tính lại HMAC-SHA256,\nso sánh chữ ký, kiểm tra exp


alt Chữ ký hợp lệ và vé còn hạn

    ' ----------------------------------------------
    ' KIỂM TRA VÉ BỊ THU HỒI
    ' ----------------------------------------------

    FN -> BL : GetItem(ticketId)
    BL --> FN : Kết quả tra cứu

    alt Vé không bị thu hồi

        ' ------------------------------------------
        ' GHI CÓ ĐIỀU KIỆN - CHỐNG CHECK-IN TRÙNG
        ' ------------------------------------------

        FN -> TK : UpdateItem status = CHECKED_IN\n[điều kiện: status = ISSUED\nAND attribute_not_exists(checkedInAt)]

        alt Điều kiện đúng (lần quét đầu tiên)

            TK --> FN : Cập nhật thành công
            FN --> API : 200 OK {fullName}
            API --> UI : 200 OK
            UI --> NV : Hiển thị "Check-in thành công"

        else Điều kiện sai (vé đã check-in)

            TK --> FN : ConditionalCheckFailedException
            FN --> API : 409 ALREADY_CHECKED_IN
            API --> UI : 409
            UI --> NV : Hiển thị "Vé đã được sử dụng"

        end

    else Vé đã bị thu hồi

        FN --> API : 403 REVOKED
        API --> UI : 403
        UI --> NV : Hiển thị "Vé đã bị thu hồi"

    end

else Chữ ký sai hoặc vé hết hạn

    FN --> API : 401 INVALID_SIGNATURE / 410 EXPIRED
    API --> UI : 401 / 410
    UI --> NV : Hiển thị "Vé không hợp lệ"

end

@enduml
"""


# ----------------------------------------------------------------------
# 2. SEQUENCE DIAGRAM
# NGHIỆP VỤ: ĐĂNG KÝ SỰ KIỆN VÀ PHÁT HÀNH VÉ QR
# ----------------------------------------------------------------------

puml_register = r"""
@startuml

title BIỂU ĐỒ TUẦN TỰ - ĐĂNG KÝ SỰ KIỆN VÀ PHÁT HÀNH VÉ QR

hide footbox

actor "Người tham dự" as ND
boundary "Trang đăng ký" as UI
boundary "API Gateway\n(HTTP API)" as API
control "Lambda\nregister" as REG
control "Lambda\ngenerate-qr" as GEN
database "DynamoDB\nEvents" as EV
database "DynamoDB\nTickets" as TK
entity "Secrets Manager\n(hmac-key)" as SM
entity "Amazon S3\n(ảnh QR)" as S3
queue "Amazon SNS\n(email)" as SNS


' ==================================================
' GỬI ĐĂNG KÝ
' ==================================================

ND -> UI : Điền họ tên, email, chọn sự kiện
UI -> API : POST /register {eventId, email, fullName}
API -> REG : Gọi Lambda (proxy integration)
REG -> EV : GetItem(eventId)
EV --> REG : Thông tin sự kiện


alt Sự kiện tồn tại

    REG -> EV : UpdateItem registeredCount + 1\n[điều kiện: registeredCount < capacity]

    alt Còn chỗ

        EV --> REG : Cập nhật thành công
        REG -> TK : PutItem vé (status = ISSUED, kid)
        TK --> REG : Lưu thành công
        REG ->> GEN : Gọi bất đồng bộ (ticketId)
        REG --> API : 201 Created {ticketId}
        API --> UI : 201
        UI --> ND : Hiển thị "Đăng ký thành công"


        ' ------------------------------------------
        ' PHÁT HÀNH VÉ QR (CHẠY NỀN)
        ' ------------------------------------------

        GEN -> SM : GetSecretValue (AWSCURRENT)
        SM --> GEN : Khóa HMAC + kid
        GEN -> GEN : Ký payload ticketId.eventId.exp.kid,\ntạo ảnh QR
        GEN -> S3 : PutObject qr/{ticketId}.png
        S3 --> GEN : Lưu thành công
        GEN -> SNS : Publish link GET /tickets/{id}/qr
        SNS --> ND : Email chứa link vé

    else Hết chỗ

        EV --> REG : ConditionalCheckFailedException
        REG --> API : 409 EVENT_FULL
        API --> UI : 409
        UI --> ND : Hiển thị "Sự kiện đã hết chỗ"

    end

else Sự kiện không tồn tại

    REG --> API : 404 EVENT_NOT_FOUND
    API --> UI : 404
    UI --> ND : Hiển thị "Không tìm thấy sự kiện"

end

@enduml
"""


# ----------------------------------------------------------------------
# THỰC THI CHƯƠNG TRÌNH
# ----------------------------------------------------------------------

if __name__ == "__main__":

    print("==================================================")
    print(" TẠO CÁC BIỂU ĐỒ TUẦN TỰ - EVENTQR")
    print("==================================================")

    # Lưu thêm mã nguồn PlantUML để đưa lên repo
    with open("Sequence_CheckIn.puml", "w", encoding="utf-8") as f:
        f.write(puml_checkin)

    with open("Sequence_DangKy.puml", "w", encoding="utf-8") as f:
        f.write(puml_register)

    download_diagram(
        puml_checkin,
        "Sequence_CheckIn.png"
    )

    download_diagram(
        puml_register,
        "Sequence_DangKy.png"
    )

    print("==================================================")
    print("                  KẾT THÚC")
    print("==================================================")
