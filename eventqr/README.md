# EventQR – Hệ thống quản lý sự kiện và check-in bằng mã QR

Báo cáo cuối kì tuần 1 – Môn: Cloud Computing - Đợt 2, HK1 2026–2027 · GVHD: Huỳnh Xuân Phụng

| Thành viên | MSSV | Vai trò |
|---|---|---|
| Trương Hưởng Ân | 24110005 | Nhóm trưởng – Kiến trúc và bảo mật |
| Vạn Thành Phát | 24110044 | Thành viên – Dữ liệu và hạ tầng |

## Báo cáo

- Tuần 1: [docs/Bao_cao_cuoi_ky.pdf](docs/Bao_cao_cuoi_ki_tuan_1.pdf)
- Worklog: [docs/worklog.md](docs/worklog.md)

## Kiến trúc

Hệ thống serverless trên AWS (Learner Lab, region us-east-1, mọi Lambda dùng LabRole):
API Gateway (HTTP API) → Lambda → DynamoDB / S3 / SNS / Secrets Manager, giám sát bằng CloudWatch.

![Kiến trúc](docs/architecture.png)

- Đăng ký: `POST /register` → Lambda `register` → bảng Tickets → Lambda `generate-qr` (ký HMAC, lưu ảnh QR vào S3, gửi link qua SNS).
- Check-in: `POST /checkin` → Lambda `checkin` → xác minh HMAC và hạn dùng → tra Blocklist → ghi có điều kiện vào Tickets (chống check-in trùng).
- Thống kê: `GET /stats`.

Chi tiết thiết kế: [docs/design.md](docs/design.md). Sơ đồ tuần tự: [đăng ký](docs/Sequence_DangKy.png), [check-in](docs/Sequence_CheckIn.png).

## Trạng thái

| Tuần | Nội dung | Trạng thái |
|---|---|---|
| 1 | Tìm hiểu dịch vụ, thiết kế, dựng hạ tầng nền (S3, DynamoDB, SNS, Secrets Manager, Lambda + HTTP API thử nghiệm), gắn tag | Hoàn thành |
| 2 | Lambda register, generate-qr, checkin, stats; trang check-in | Chưa làm |
| 3 | Bảo mật (blocklist, xoay khóa), CloudWatch alarm và dashboard, IaC | Chưa làm |
| 4 | Load test 500 lượt quét, DR drill, phân tích chi phí, báo cáo cuối | Chưa làm |

## Cấu trúc thư mục

```
docs/            báo cáo, sơ đồ (.drawio,.png), thiết kế, worklog
evidence/week1/  ảnh bằng chứng tuần 1, đặt tên theo số hình trong báo cáo
infra/           script AWS CLI dựng và dọn hạ tầng tuần 1
lambdas/         mã nguồn các hàm Lambda (tuần 1 mới có hello)
web/checkin/     trang quét QR (tuần 2)
loadtest/        kịch bản load test (tuần 3–4)
```

## Tài nguyên AWS (tài khoản 9923-8242-0471, us-east-1)
| Tài nguyên | Loại |
|---|---|
| eventqr-24110005-qr | S3 bucket (private, SSE-S3) |
| eventqr-events, eventqr-tickets, eventqr-blocklist | DynamoDB (On-demand; Tickets bật PITR, Blocklist bật TTL) |
| eventqr-ticket-notify | SNS topic |
| eventqr/hmac-key | Secrets Manager |
| eventqr-hello-fn + HTTP API | Lambda (Python 3.12, LabRole) + API Gateway |

Mọi tài nguyên gắn tag `Project=EventQR`, `Owner=<MSSV>`.

## Bảo mật
Không commit khóa HMAC, access key hay file `.env`. Khóa HMAC chỉ nằm trong AWS Secrets Manager. Ảnh bằng chứng không chụp giá trị secret.

## Sử dụng AI
Một phần cấu trúc repo, script, sơ đồ và bản nháp tài liệu có sự hỗ trợ của Claude (Anthropic). 
Nhóm đã chạy thử trên Learner Lab, chỉnh sửa và chịu trách nhiệm giải thích toàn bộ nội dung.
Sử dụng Claude cowork, hỗ trợ lên ý tưởng cho bài và hướng dẫn cấu hình cho bài như thế nào. Hỗ trợ kiểm tra sơ đồ kiến trúc cho đề tài và biểu đồ tuần tự thể hiện cho cách hoạt động của các đối tượng sử dụng trong đề tài đã đúng hay chưa.
Check các hình ảnh mà nhóm chụp xem có phù hợp với cấu hình không.
Phân tích xem phân chia việc cho các thành viên trong nhóm có phù hợp không.



