# Hướng dẫn MQTT - Smart Locker

Tài liệu này mô tả cách firmware tủ giao tiếp với backend qua MQTT, cách theo dõi bằng MQTTX, tên topic, payload và ý nghĩa của từng bản tin.

## 1. Thông tin chung

- Locker ID hiện cấu hình là `Tu_1`. Thay `{id}` trong tài liệu bằng Locker ID thực tế của tủ.
- Topic của một tủ có dạng `ptit/{id}/...`, ví dụ `ptit/Tu_1/verified/order`.
- Topic phân biệt chữ hoa/chữ thường. Firmware hiện dùng topic chữ thường.
- **Tủ gửi lên backend:** payload thường là JSON có `locker_id`. Ngoại lệ là topic trạng thái kết nối `status`, gửi chuỗi `ONLINE`/`OFFLINE`.
- **Backend gửi xuống tủ:** payload là chuỗi thuần, không bọc JSON.
- Tủ chỉ subscribe các topic dưới `ptit/{id}/`; do đó kết quả xác minh/lệnh mở gửi vào topic của sai Locker ID sẽ không được tủ nhận.
- Các topic nghiệp vụ dùng QoS 1 (giao ít nhất một lần), vì vậy backend nên xử lý lặp an toàn, đặc biệt với event và lệnh có tác động.
- Các topic dưới đây là hợp đồng firmware/backend. Khi đổi tên hoặc payload phải cập nhật cả hai phía.

## 2. Kết nối broker

Thiết lập firmware hiện tại:

| Thuộc tính | Giá trị |
|---|---|
| Broker | `broker.emqx.io` |
| Giao thức | MQTT over TLS |
| URI | `mqtts://broker.emqx.io` |
| Cổng MQTT TLS | `8883` |
| Client ID của firmware | Locker ID, ví dụ `Tu_1` |

Firmware đồng bộ giờ qua SNTP trước khi kết nối TLS. Nếu đồng bộ giờ thất bại, firmware tiếp tục thử lại; MQTT chỉ khởi động sau khi đồng bộ giờ thành công. Wi-Fi được giám sát nền và tự thử kết nối lại: sau khi một lần thử thất bại, lần thử tiếp theo cách tối thiểu 5 giây; nếu một lần thử không hoàn tất trong 15 giây, firmware cũng thử lại. Khi Wi-Fi có IP và MQTT kết nối lại, firmware publish `ONLINE` ngay.

Broker EMQX công cộng phù hợp cho thử nghiệm. Không dùng broker công cộng để vận hành dữ liệu thật: topic không có tính riêng tư/ACL của hệ thống và người khác có thể publish nếu broker cho phép. Khi triển khai thực tế, dùng broker riêng, tài khoản riêng và ACL giới hạn quyền theo Locker ID.

## 3. Topic tủ publish lên backend

MQTT QoS của các bản tin publish nghiệp vụ là 1. Payload JSON được firmware bổ sung `locker_id` tự động, không cần ứng dụng TFT tự thêm trường này.

### 3.1 Kết nối và heartbeat

| Topic | Payload | Khi nào được gửi | Ý nghĩa |
|---|---|---|---|
| `ptit/{id}/status` | `ONLINE` hoặc `OFFLINE` | `ONLINE` QoS 1 khi kết nối, heartbeat `ONLINE` QoS 0 mỗi 30 giây; `OFFLINE` QoS 1 do Last Will khi mất kết nối bất thường | Theo dõi trạng thái kết nối của tủ. Bản tin retained; heartbeat QoS 0 để tránh xếp hàng và phát lại `ONLINE` cũ sau khi mạng có lại. Đây là ngoại lệ không phải JSON. Firmware dùng MQTT keepalive 5 giây; thời điểm broker phát Last Will còn phụ thuộc timeout của broker, vì vậy `ONLINE` retained có thể tồn tại một khoảng ngắn sau khi Wi-Fi mất. |

Ví dụ với ID `Tu_1`: `ptit/Tu_1/status`.

### 3.2 QR, thông tin nhận hàng và thao tác giao diện

| Topic | Payload mẫu | Ý nghĩa |
|---|---|---|
| `ptit/{id}/qr/shipper` | `{"locker_id":"Tu_1","qr":"<mã QR shipper>"}` | Mã QR shipper quét từ TFT. Backend xác minh rồi publish kết quả lên `verified/shipper`. |
| `ptit/{id}/qr/order` | `{"locker_id":"Tu_1","qr":"<mã QR đơn hàng>"}` | Mã đơn hàng. Backend kiểm tra đơn có lịch đặt trước hay không, rồi publish `1` hoặc `0` lên `verified/order`. |
| `ptit/{id}/qr/receive` | `{"locker_id":"Tu_1","qr":"<mã QR nhận hàng>"}` | Mã QR khách dùng để nhận hàng. Backend xác minh; nếu hợp lệ gửi lệnh mở theo luồng nhận hàng. |
| `ptit/{id}/receive/phone` | `{"locker_id":"Tu_1","phone":"090..."}` | Số điện thoại khách nhập. Backend phản hồi số đơn qua `verified/customer`. |
| `ptit/{id}/receive/method` | `{"locker_id":"Tu_1","method":"qr"}` hoặc `{"locker_id":"Tu_1","method":"otp"}` | Phương thức nhận hàng khách chọn; firmware gửi ngay khi khách chọn OTP hoặc QR. |
| `ptit/{id}/receive/otp` | `{"locker_id":"Tu_1","otp":"123456"}` | OTP khách nhập. Backend xác minh OTP. |
| `ptit/{id}/session/cancel` | `{"locker_id":"Tu_1","action":"cancel_send"}` | Tín hiệu hủy thao tác. `action` phân biệt: `cancel_send`, `cancel_receive`, `cancel_order_scan`, `cancel_receive_phone`, `cancel_receive_qr`, `cancel_receive_otp`. |
| `ptit/{id}/locker/scan_order_qr/request` | `{"locker_id":"Tu_1","action":"scan_order_qr"}` | Báo backend bắt đầu luồng quét QR đơn hàng; đây không phải nội dung QR. QR thực tế gửi trên `qr/order`. |
| `ptit/{id}/locker/select_compartment` | `{"compartment":0,"qr":"<mã QR đơn hàng>","locker_id":"Tu_1"}` | Shipper chọn ngăn trong nhánh không có đặt trước; firmware mở ngăn và gửi QR đơn cùng ngăn để backend lưu đơn. `compartment` bắt đầu từ 0. |

QR shipper, QR đơn và QR nhận hàng có topic riêng để backend không nhầm mục đích của mã.

### 3.3 Trạng thái ngăn và sự kiện giao dịch

`N` trong topic là số ngăn bắt đầu từ **1** (ngăn 1 hoặc ngăn 2).

| Topic | Payload mẫu | Ý nghĩa |
|---|---|---|
| `ptit/{id}/compartment/N/status` | `{"has_item":1,"ir_detected":1,"door_closed":1,"weight":120.5,"locker_id":"Tu_1"}` | Trạng thái hiện tại của ngăn. Firmware publish khi có thay đổi trạng thái hàng/IR/cửa, hoặc gửi lại sau khi thoát bảo trì. Không phải heartbeat định kỳ. |
| `ptit/{id}/compartment/N/event` | `{"status":"deposit_success","weight":120.5,"compartment":1,"locker_id":"Tu_1"}` | Sự kiện nghiệp vụ sau thao tác gửi/nhận hàng. `compartment` trong payload bắt đầu từ **1**. |

Các trường status:

- `has_item`: `1` có hàng, `0` không phát hiện hàng.
- `ir_detected`: `1` IR phát hiện vật cản, `0` không phát hiện. Trường này chỉ phản ánh cảm biến IR; `has_item` vẫn được tính từ IR **hoặc** loadcell.
- `door_closed`: `1` cửa đóng, `0` cửa mở.
- `weight`: trọng lượng do loadcell đo, đơn vị gram.

Các loại event hiện firmware gửi:

| `status` | Trường bổ sung | Ý nghĩa |
|---|---|---|
| `deposit_success` | `weight`, `compartment` | Shipper đã đặt hàng và đóng cửa; cân phát hiện hàng. |
| `deposit_cancelled` | `reason:"no_item_detected"`, `compartment` | Cửa đóng nhưng không phát hiện hàng. |
| `pickup_success` | `door_closed`, `compartment` | Khách lấy hàng thành công. `door_closed` là `0` nếu xác nhận khi cửa còn mở, hoặc `1` nếu xác nhận sau khi đóng cửa. |
| `item_uncollected` | `weight`, `compartment` | Cửa đã đóng nhưng hàng vẫn còn trong ngăn. |

`N` trong topic status/event tính từ 1, còn chỉ số `compartment` trong lệnh mở và bản tin chọn ngăn tính từ 0. Backend cần chuyển đổi nếu lưu theo số ngăn bắt đầu từ 1.

## 4. Topic backend publish xuống tủ

Firmware subscribe các topic dưới đây theo QoS 1. Payload gửi xuống là **Plaintext**, không phải JSON.

| Topic | Payload | Ý nghĩa và phản ứng của tủ |
|---|---|---|
| `ptit/{id}/verified/shipper` | `1` / `0` | Kết quả xác minh shipper: với luồng gửi, `1` mở màn hình chọn phương thức gửi; với luồng thu hồi, `1` đưa TFT về trạng thái chờ web gửi `locker/open`; `0` báo QR shipper không hợp lệ. |
| `ptit/{id}/verified/order` | `1` / `0` | Kết quả tra lịch đặt trước cho QR đơn: `1` backend tiếp tục gửi lệnh mở ngăn đã đặt; `0` TFT hiển thị các ngăn khả dụng để shipper chọn. |
| `ptit/{id}/verified/customer` | số nguyên `-1`, `0` hoặc `n` | Kết quả tra số điện thoại: `-1` không tồn tại; `0` không có đơn; số dương `n` là số đơn tìm được. |
| `ptit/{id}/verified/qr_otp/failed` | `-1` | QR/OTP nhận hàng không hợp lệ; TFT hiện thông báo sai mã. Giao diện hiện tại điều hướng về màn hình nhập OTP. |
| `ptit/{id}/locker/open` | `<index>,<mode>` ví dụ `0,deposit`, `1,pickup`, `0,reclaim` hoặc `0,emergency` | Mở ngăn. `index` bắt đầu từ 0; `deposit` là gửi hàng, `pickup` là khách nhận hàng, `reclaim` là shipper thu hồi hàng. `emergency` là admin mở khẩn cấp và không bắt đầu hoặc thay đổi giao dịch. |
| `ptit/{id}/maintenance/locker` | `1` / `0` | Bật/tắt bảo trì toàn tủ. Khi bật, tủ khóa luồng thao tác thường và hiện màn hình bảo trì. Nên publish retained để khôi phục trạng thái sau reconnect. |
| `ptit/{id}/maintenance/compartment` | `<idx1>,<state1>,<idx2>,<state2>` ví dụ `0,1,1,0` | Snapshot trạng thái bảo trì của cả hai ngăn trong một retained message. `idx1` cố định là `0`, `idx2` cố định là `1`; state `1` là bảo trì, `0` là hoạt động. |

### Lưu ý lệnh mở ngăn

- Ngăn đã đặt trước: sau `verified/order = 1`, backend xác định ngăn đã đặt và gửi `locker/open` với mode `deposit`; luồng này không yêu cầu shipper nhập lại SĐT người nhận.
- Không có đặt trước: sau `verified/order = 0`, TFT hiển thị các ngăn khả dụng để shipper chọn trực tiếp. Firmware **tự mở ngăn ngay** khi chọn và publish `locker/select_compartment` gồm QR đơn và ngăn để backend lưu đơn. Backend không cần gửi thêm `locker/open` cho lựa chọn này.
- Nhận hàng: sau khi backend xác minh đúng, backend gửi `locker/open` với mode `pickup`.
- Không gửi `locker/open` retained; đây là lệnh tức thời, không nên được phát lại khi client reconnect.
- Firmware bỏ qua retained message trên các topic xác minh và điều khiển; chỉ trạng thái bảo trì retained được áp dụng sau reconnect.

## 5. Cách theo dõi và thử bằng MQTTX

### Import cấu hình theo dõi

1. Trong MQTTX, chọn **Import Data**.
2. Chọn định dạng **JSON** và import file [`mqttx-Tu_1-import.json`](./mqttx-Tu_1-import.json).
3. Kết nối profile **Smart Locker Tu_1**.
4. File có subscription riêng cho các topic tủ gửi lên và topic phản hồi/lệnh. Để xem nhanh toàn bộ traffic, có thể thêm một subscription `ptit/Tu_1/#` (QoS 1).

MQTTX import tạo profile và danh sách **subscriptions** để theo dõi. Nó không tự publish lệnh, không cấu hình backend, và cũng không tự thay đổi topic firmware.

### Publish thử một bản tin backend -> tủ

Trong MQTTX, chọn **Plaintext**, nhập topic đầy đủ và payload tương ứng. Thử nghiệm lệnh mở khóa có tác động phần cứng; chỉ dùng khi đang kiểm soát tủ:

| Mục đích thử | Topic | Payload |
|---|---|---|
| Hiển thị các ngăn khả dụng | `ptit/Tu_1/verified/order` | `0` |
| Báo QR đơn đã đặt trước | `ptit/Tu_1/verified/order` | `1` |
| Mô phỏng shipper đã xác minh | `ptit/Tu_1/verified/shipper` | `1` |
| Bật bảo trì tủ | `ptit/Tu_1/maintenance/locker` | `1` |
| Tắt bảo trì tủ | `ptit/Tu_1/maintenance/locker` | `0` |
| Bảo trì ngăn 1 | `ptit/Tu_1/maintenance/compartment` | `0,1,1,0` |
| Bảo trì ngăn 2 | `ptit/Tu_1/maintenance/compartment` | `0,0,1,1` |
| Bảo trì cả hai ngăn | `ptit/Tu_1/maintenance/compartment` | `0,1,1,1` |
| Không ngăn nào bảo trì | `ptit/Tu_1/maintenance/compartment` | `0,0,1,0` |

Với trạng thái bảo trì, bật **Retain** để firmware nhận lại trạng thái khi reconnect. Mỗi lần một ngăn thay đổi, backend phải gửi lại trạng thái hiện tại của cả hai ngăn trong payload. Không bật Retain cho kết quả xác minh hay lệnh mở vì đây là phản hồi theo một giao dịch cụ thể, không phải trạng thái bền vững. Khi thử thủ công, nên tạm dừng backend để tránh backend đồng thời phản hồi các bản tin test.

## 6. Luồng nghiệp vụ đầy đủ

### Shipper gửi hàng

1. TFT bắt đầu quét shipper; firmware publish QR lên `qr/shipper`.
2. Backend publish `1` hoặc `0` lên `verified/shipper`.
3. Khi xác minh thành công, shipper chọn quét QR đơn. Firmware publish request `locker/scan_order_qr/request`, sau đó publish mã lên `qr/order`.
4. Backend tra đơn và publish kết quả lên `verified/order`.
5. Nếu kết quả là `1`, backend gửi `locker/open` cho ngăn đã đặt với mode `deposit`.
6. Nếu kết quả là `0`, TFT hiển thị các ngăn trống khả dụng. Shipper chọn ngăn; firmware mở ngăn ngay và publish `locker/select_compartment` gồm mã đơn và ngăn được chọn.
7. Shipper đặt hàng, đóng cửa. Firmware kiểm tra cửa/loadcell và publish `deposit_success` hoặc `deposit_cancelled`.

### Shipper thu hồi hàng

1. Shipper bấm **THU HOI HANG** trên TFT và quét mã shipper. Firmware publish mã lên `qr/shipper` với trường `action` là `reclaim`.
2. Backend xác minh rồi publish `1` hoặc `0` lên `verified/shipper`.
3. Sau khi xác minh thành công, TFT chờ backend gửi `locker/open` với mode `reclaim`, ví dụ `0,reclaim`.
4. Shipper lấy hàng ra và đóng cửa. Firmware publish `reclaim_success` nếu ngăn trống, hoặc `reclaim_failed` nếu hàng vẫn còn trong ngăn.

### Khách nhận hàng

1. Khách nhập số điện thoại; firmware publish lên `receive/phone`.
2. Backend trả số đơn trên `verified/customer`.
3. Khi khách chọn phương thức, firmware gửi `receive/method` với `method` là `otp` hoặc `qr`. Sau đó OTP được gửi lên `receive/otp`, hoặc mã QR lên `qr/receive`.
4. Nếu xác minh đúng, backend gửi `locker/open` với mode `pickup`; nếu sai, backend gửi `verified/qr_otp/failed` với payload `-1`.
5. Firmware theo dõi thao tác lấy hàng và publish `pickup_success` hoặc `item_uncollected`.

## 7. Danh sách subscriptions firmware

Đây là các topic firmware chủ động subscribe khi kết nối MQTT:

```text
ptit/{id}/maintenance/locker
ptit/{id}/maintenance/compartment
ptit/{id}/verified/shipper
ptit/{id}/verified/order
ptit/{id}/verified/customer
ptit/{id}/locker/open
ptit/{id}/verified/qr_otp/failed
```

Các topic này nhận lệnh/kết quả từ backend. Những topic QR, nhận hàng, trạng thái ngăn và event là topic firmware **publish lên**, không phải topic firmware subscribe.

## 8. Troubleshooting nhanh

- **Không thấy bản tin:** kiểm tra thiết bị và MQTTX cùng broker/port, TLS đang bật, và MQTTX subscribe đúng `ptit/{id}/...`.
- **Tủ không nhận kết quả backend:** kiểm tra topic có đúng Locker ID, đúng chữ hoa/thường, và payload là chuỗi thuần như `0`, `1`, `-1`, `0,deposit`.
- **Backend không thấy QR/OTP:** kiểm tra subscription của backend; payload JSON đã có `locker_id`.
- **TFT báo không có ngăn trống:** ngăn có thể đang chứa hàng, cửa đang mở, ngăn bảo trì, hoặc loadcell bị lỗi.
- **Topic cũ vẫn hiện trong MQTTX:** xóa subscription cũ như `ptit/QR_send`, `ptit/rec/otp`; chúng không thuộc hợp đồng topic mới theo Locker ID.

## 9. Ghi chú tương thích backend

Hợp đồng trong tài liệu này dùng topic theo Locker ID, chữ thường, ví dụ `verified/shipper` và `verified/qr_otp/failed`. Backend cần publish/subscribe đúng tên mới. Tên topic MQTT không được tự động đổi giữa firmware và backend; sai khác dù chỉ chữ hoa/thường hoặc dấu gạch dưới cũng khiến hai phía không giao tiếp.
