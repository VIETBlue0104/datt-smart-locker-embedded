from pathlib import Path
from copy import deepcopy
import hashlib, json, re
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'DeCuong_V4.docx'
OUT = ROOT/'DeCuong_V4_BanThamKhao_ChinhSua.docx'
doc = Document(SRC)
for name in ['List Bullet','Heading 1','Heading 2','Heading 3','Heading 4']:
    if name not in doc.styles:
        s=doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
        s.base_style=doc.styles['Normal']
        if name.startswith('Heading'):
            level=int(name[-1])
            s.font.bold=True;s.font.size=Pt(17-level)
            ol=OxmlElement('w:outlineLvl');ol.set(qn('w:val'),str(level-1));s.element.get_or_add_pPr().append(ol)
before_hash = hashlib.sha256(SRC.read_bytes()).hexdigest()
changes=[]

def allp():
    return [Paragraph(e,doc._body) for e in doc.element.body.iter(qn('w:p'))]

def text(p): return ''.join(t.text or '' for t in p._p.iter(qn('w:t')))

def write(p,new):
    old=text(p)
    if old==new:return
    # Keep drawing runs and paragraph properties; local prose replacements do not touch images.
    prop=deepcopy(p.runs[0]._r.rPr) if p.runs and p.runs[0]._r.rPr is not None else None
    for child in list(p._p):
        if child.tag==qn('w:pPr'):continue
        if any(e.tag in (qn('w:drawing'),qn('w:pict')) for e in child.iter()):continue
        p._p.remove(child)
    r=p.add_run(new)
    if prop is not None:r._r.insert(0,prop)
    changes.append({'old':old,'new':new})

def replace(prefix,new):
    matches=[p for p in allp() if text(p).startswith(prefix)]
    if len(matches)!=1:raise ValueError(f'{prefix[:65]}: {len(matches)} matches')
    write(matches[0],new)
    return matches[0]

def para_after(anchor,content,style=None):
    el=OxmlElement('w:p'); anchor._p.addnext(el)
    p=Paragraph(el,doc._body)
    p.style=style or 'Normal'; p.add_run(content)
    return p

def table_after(anchor,headers,rows,widths=None):
    table=doc.add_table(rows=1, cols=len(headers))
    table.style='Table Grid'; table.alignment=WD_TABLE_ALIGNMENT.CENTER
    for c,s in zip(table.rows[0].cells,headers):c.text=s
    for row in rows:
        for c,s in zip(table.add_row().cells,row): c.text=str(s)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    for ri,row in enumerate(table.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for ci,c in enumerate(row.cells):
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if widths:c.width=Cm(widths[ci])
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(3)
                p.paragraph_format.space_before=Pt(3)
                p.paragraph_format.line_spacing=1.05
                for run in p.runs:
                    run.font.name='Times New Roman';run.font.size=Pt(11)
                    run.bold=ri==0
    anchor._p.addnext(table._tbl)
    return table

# Cover and general scope.
replace('ĐỀ CƯƠNG ĐỒ ÁN TỐT NGHIỆP','BÁO CÁO ĐỒ ÁN TỐT NGHIỆP\nBẢN THAM KHẢO ĐÃ BIÊN TẬP')
replace('ĐỀ TÀI: BẢN ĐỒ HỆ THỐNG','BẢN ĐỒ HỆ THỐNG TỦ GIAO NHẬN ĐỒ THÔNG MINH ỨNG DỤNG IoT')
replace('Về phạm vi triển khai, hệ thống quản lý', 'Phạm vi tham chiếu trong báo cáo gồm một tủ vật lý hai ngăn và chín tủ ảo theo bộ dữ liệu khởi tạo của mã nguồn. Tủ vật lý sử dụng ESP32, cảm biến cửa, loadcell kết hợp HX711, cảm biến hồng ngoại, khóa điện và màn hình cảm ứng. Các tủ ảo là bản ghi khai báo gồm định danh, vị trí, ngăn và trạng thái phục vụ thử nghiệm giao diện, sức chứa và bản đồ; không có số liệu cảm biến thực. Khi thử nghiệm với cơ sở dữ liệu khác, nhóm cần ghi lại số lượng tủ thực tế trong hồ sơ thử nghiệm. Vị trí tủ được đăng ký bằng tên, địa chỉ và tọa độ; hệ thống hỗ trợ tra cứu và xem đường đi đến tủ.')
replace('Kết quả dự kiến của đề tài gồm các sản phẩm.', 'Sản phẩm của đề tài gồm mô hình tủ vật lý hai ngăn, firmware ESP32, máy chủ Spring Boot, cơ sở dữ liệu MySQL và giao diện React tích hợp bản đồ Leaflet. Các bản ghi tủ ảo được sử dụng để khảo sát chức năng quản lý và hiển thị nhiều địa điểm. Mức độ đáp ứng yêu cầu của các sản phẩm phải được xác định bằng kết quả thử nghiệm ở Chương 3, không suy ra chỉ từ việc đã có mã nguồn.')
replace('Về phạm vi triển khai, mô hình gồm', 'Mô hình tham chiếu gồm mười bản ghi tủ: một tủ vật lý hai ngăn và chín tủ ảo trong dữ liệu khởi tạo. Tủ vật lý kiểm chứng hoạt động thiết bị và trao đổi dữ liệu MQTT. Tủ ảo không có bộ điều khiển hay cảm biến, được dùng để kiểm tra quản lý danh mục, sức chứa và bản đồ. Số lượng này mô tả dữ liệu khởi tạo, không thay thế số lượng cần ghi nhận khi chạy thử trên cơ sở dữ liệu thực tế.')

# Chapter 1: conceptual basis, not unsupported implementation promises.
replace('GPIO (General Purpose Input/Output)', 'GPIO là chân vào/ra số để đọc trạng thái logic hoặc điều khiển ngoại vi. GPIO ESP32 làm việc ở mức 3,3 V; các chân GPIO34–GPIO39 chỉ có chức năng đầu vào và không có điện trở kéo lên/kéo xuống nội. Do đó, cảm biến cửa nối GPIO34 và GPIO35 cần điện trở kéo ngoài. Khóa 12 V được điều khiển qua mạch công suất thay vì nối trực tiếp vào GPIO. Mạch NPN/MOSFET dùng chung GND trong mô hình là mạch đệm chuyển mức và đóng cắt tải, không tạo cách ly điện [2].')
replace('Cảm biến MC-38 là loại công tắc từ', 'MC-38 gồm công tắc từ và nam châm; trạng thái tiếp điểm thay đổi theo khoảng cách giữa hai phần. Với cách đấu nối trong mô hình, tiếp điểm đóng kéo chân vào xuống GND, còn tiếp điểm hở cho mức cao nhờ điện trở ngoài. Cần kiểm tra biến thể tiếp điểm và hướng lắp thực tế trước khi gán mức logic cho trạng thái cửa. Hiện tượng nảy tiếp điểm có thể giảm bằng bộ lọc RC hoặc lọc phần mềm; việc đọc định kỳ đơn thuần chưa phải thuật toán chống dội nhiều mẫu. Thông số khoảng cách tác động phải bổ sung theo tài liệu của đúng linh kiện được lắp.')
replace('HX711 là bộ chuyển đổi ADC', 'HX711 là ADC 24 bit có bộ khuếch đại tín hiệu vi sai, sử dụng hai đường DT và SCK theo giao thức riêng. Hiệu chuẩn cân gồm xác định giá trị không tải và hệ số đổi từ số đếm ADC sang khối lượng bằng vật chuẩn. Lấy trung bình nhiều mẫu và kiểm tra độ ổn định là các phương pháp giảm nhiễu có thể sử dụng; cần phân biệt phương pháp lý thuyết với thuật toán thực sự có trong firmware. Trong phiên bản khảo sát, trung bình mười mẫu được áp dụng khi tare; vòng đo vận hành đọc từng mẫu [10], [11].')
replace('Bên cạnh cảm biến tải trọng, hệ thống sử dụng', 'Cảm biến hồng ngoại phản xạ phát hiện vật thông qua tín hiệu phản xạ thu được. Mạch so sánh trên module tạo tín hiệu số để ESP32 đọc. Khả năng phát hiện phụ thuộc khoảng cách, hướng lắp, màu sắc và bề mặt vật; vì vậy không thể suy ra độ tin cậy chỉ từ nguyên lý. Cần bổ sung model, điện áp đầu ra và kết quả thử với kiện sáng màu, tối màu, mỏng và đặt lệch vùng phát hiện. Đầu vào ESP32 phải được bảo đảm ở mức điện áp phù hợp [2].')
replace('Việc dùng thêm cảm biến hồng ngoại xuất phát', 'Cân và IR bổ sung cho nhau: hàng nhẹ có thể không vượt ngưỡng cân nhưng vẫn tạo tín hiệu IR. Quy tắc có hàng trong firmware là phép OR giữa phát hiện bằng cân và IR; ngăn chỉ được coi là trống khi cả hai không phát hiện. Quy tắc này cũng có thể giữ trạng thái có hàng khi IR báo sai hoặc cân bị trôi, nên hiệu quả cần đánh giá bằng thử nghiệm, không khẳng định trước rằng luôn chính xác hơn cảm biến đơn. Ngưỡng phát hiện và điều kiện xử lý lỗi được trình bày ở mục 2.5.1.')
replace('Thiết bị nhập và hiển thị đóng vai trò', 'Giao diện tại tủ gồm đầu đọc GM65 và màn hình TFT cảm ứng. GM65 giải mã QR/mã vạch rồi truyền chuỗi ký tự qua UART; người nhận nhập số điện thoại và OTP qua bàn phím trên màn hình. Đọc được chuỗi mã chỉ xác nhận dữ liệu đã được thu nhận; tính hợp lệ, thời hạn và quyền sử dụng được kiểm tra tại máy chủ. Nhờ tách thu nhận dữ liệu khỏi xác thực, cùng một đầu đọc có thể phục vụ mã nhân viên, mã vận đơn và mã nhận hàng [7].')
replace('Đầu đọc mã GM65 là module', 'GM65 tích hợp cảm biến ảnh và bộ giải mã nên ESP32 không xử lý ảnh QR. Hai phía được cấu hình thống nhất UART 9600 baud, tám bit dữ liệu, không parity và một bit dừng. Chế độ quét được thiết lập theo hướng dẫn module [7]. Trong firmware khảo sát, cờ scan_enabled chỉ cho phép hoặc bỏ qua chuỗi đã nhận; chưa có cơ sở xem cờ này là lệnh tắt phần cứng đầu đọc hay biện pháp tiết kiệm năng lượng.')
replace('Phần mềm nhúng của hệ thống được viết', 'Firmware viết bằng C trên ESP-IDF và sử dụng FreeRTOS để phân chia tác vụ đọc mã, cảm biến, giao diện, cảnh báo và xử lý giao dịch. Tác vụ có thể chờ bằng queue hoặc nhường CPU bằng hàm trễ. Việc tách tác vụ giảm ảnh hưởng giữa các công việc nhưng không loại bỏ mọi thao tác chặn: hàm mở khóa hiện giữ xung một giây trong ngữ cảnh gọi. Tính đáp ứng cần được kiểm tra theo từng đường xử lý [2].')
replace('Chương trình được tổ chức thành các mô-đun độc lập', 'Mã nguồn gồm các component Wi-Fi, MQTT, HX711, GM65 và khóa; phần hiển thị/cảm ứng nằm ở main/display_touch.c và main/gui.c. Việc đọc MC-38, IR và điều phối giao dịch còn tập trung trong main/main.c. Cách tổ chức hiện tại đã phân tách một số driver nhưng chưa đóng gói hoàn toàn mọi cảm biến thành module độc lập. Tách lớp driver, trạng thái giao dịch và giao tiếp mạng là hướng cải thiện khả năng kiểm thử.')
replace('Logic hoạt động chính được mô hình hóa', 'Quy trình có thể mô tả bằng các trạng thái chờ thao tác, thu nhận mã, chờ xác thực, mở khóa, chờ thao tác với hàng và xử lý ngoại lệ. Trong mã nguồn, các màn hình và cờ theo từng ngăn cùng biểu diễn trạng thái; chưa có một máy trạng thái duy nhất bao quát toàn bộ hệ thống. Bộ đếm chờ cảm biến và cảnh báo cửa mở lâu đã được triển khai, nhưng chưa nên khẳng định mọi bước chờ xác thực đều có timeout. Mô hình trạng thái trong báo cáo cần phân biệt thiết kế nghiệp vụ với cách cài đặt thực tế.')
replace('Để trao đổi dữ liệu với máy chủ, phần mềm nhúng', 'ESP32 kết nối Wi-Fi ở chế độ trạm và dùng MQTT để gửi mã quét, dữ liệu ngăn và sự kiện, đồng thời nhận kết quả xác thực và lệnh. Tự kết nối lại Wi-Fi được xử lý qua sự kiện. Kết nối mạng là điều kiện để xác thực trực tuyến; tuy nhiên khả năng ngăn mọi thao tác cũ trong lúc mất mạng và phục hồi giao dịch sau mất điện chưa được chứng minh. Các giới hạn đó được tách khỏi chức năng đã có trong phần đánh giá độ tin cậy.')
replace('REST (Representational State Transfer)', 'REST là phong cách kiến trúc với các ràng buộc như giao diện thống nhất và yêu cầu độc lập về ngữ cảnh xử lý [13]. Hệ thống sử dụng HTTP và JSON để xây dựng API theo tài nguyên. Backend tra cứu token phiên trong auth_sessions nên không nên tuyên bố toàn bộ hệ thống tuân thủ REST thuần túy hoặc hoàn toàn không lưu trạng thái xác thực. Trong báo cáo, thuật ngữ REST API được dùng theo cách tổ chức giao diện HTTP phổ biến.')
replace('Một số nguyên tắc chính của REST', 'HTTP quy định ngữ nghĩa phương thức và mã trạng thái: GET để đọc tài nguyên; POST cho thao tác xử lý/tạo mới; PUT và DELETE có tính lũy đẳng về tác động dự kiến, không có nghĩa mọi lần gọi phải trả cùng nội dung hoặc mã phản hồi. API vẫn cần xác thực và kiểm tra quyền tại máy chủ. CORS điều khiển truy cập từ trình duyệt, không thay thế phân quyền [12].')
replace('Trong hệ thống, TLS được áp dụng cho cả hai kênh', 'Kênh ESP32–broker trong mã nguồn sử dụng MQTT qua TLS với xác minh chứng chỉ broker; backend cũng cấu hình kết nối TLS tới broker. Cấu hình web tham chiếu gọi API qua HTTP tại localhost, chưa có bằng chứng triển khai HTTPS đầu cuối. Khi đưa ra mạng ngoài, cần cấu hình HTTPS và kiểm tra chứng chỉ ở điểm kết thúc TLS. TLS bảo vệ kênh truyền nhưng không tự cấp quyền publish/subscribe; tài khoản và ACL phải được triển khai tại broker [4].')
replace('Một điểm cần phân biệt rõ là bản chất', 'Dữ liệu cảm biến thực chỉ được thu từ tủ vật lý. Những tủ ảo khai báo trong cơ sở dữ liệu không có thiết bị tạo số đo, nên chỉ phục vụ đánh giá danh mục, sức chứa và chức năng bản đồ. Khi dùng MQTTX để giả lập sự kiện, nhóm phải ghi rõ đó là dữ liệu kiểm thử do công cụ phát, không trình bày như phép đo từ phần cứng.')
replace('Vị trí của tủ gần như cố định, còn trạng thái', 'Tọa độ tủ ít thay đổi, còn trạng thái và sức chứa biến đổi theo giao dịch. Về thiết kế, có thể tách dữ liệu cấu hình khỏi dữ liệu động để giảm dung lượng truyền. Tuy nhiên chỉ được kết luận đã truyền phần thay đổi khi API và frontend thực sự triển khai cách đó. Phiên bản khảo sát còn lấy lại danh sách qua HTTP; dữ liệu bản đồ không phải luồng đẩy thay đổi liên tục từ máy chủ.')
replace('Có hai phương án để cập nhật trạng thái lên giao diện.', 'Hai cơ chế cập nhật phổ biến là polling qua HTTP và máy chủ đẩy qua kết nối như WebSocket hoặc SSE. Polling dễ triển khai nhưng tạo yêu cầu cả khi dữ liệu không đổi. Độ trễ đầu cuối bao gồm thu nhận cảm biến, truyền MQTT, xử lý máy chủ, thời gian chờ lần lấy dữ liệu và dựng giao diện; không chỉ bằng chu kỳ polling. Khi mạng hoặc dịch vụ lỗi, độ trễ có thể vượt chu kỳ. Việc có thư viện WebSocket trong dependency chưa chứng minh ứng dụng đã dùng cơ chế đẩy.')

# Chapter 2: faithfully describe the implementation.
replace('Nhóm giao diện và bản đồ phục vụ', 'Giao diện React phục vụ người giao hàng, người nhận và quản trị viên, trao đổi với backend bằng HTTP API và Bearer token trong cấu hình thử nghiệm. Bản đồ dùng Leaflet làm lớp hiển thị; nguồn ô nền và định tuyến được tách khỏi dữ liệu nghiệp vụ. Google là nguồn ô nền chính đang được gọi trong code, OpenStreetMap là nguồn dự phòng, còn OSRM cung cấp tuyến đường. Điều khoản sử dụng dịch vụ và triển khai HTTPS cần được hoàn thiện trước khi vận hành ngoài môi trường thử nghiệm.')
replace('Khối khóa gồm mạch relay', 'Khối khóa gồm khóa điện từ 12 V và mạch công suất NPN/MOSFET kênh P. GPIO chỉ cung cấp tín hiệu điều khiển mức 3,3 V; mạch công suất đóng cắt nguồn cho khóa và dùng chung GND với bộ điều khiển. Sau khi kích khóa, trạng thái cửa và hàng được theo dõi độc lập bằng cảm biến. Ngoài nhánh nhận lệnh backend, firmware còn nhánh chọn ngăn trực tiếp sau khi backend trả kết quả đơn không đặt trước; cần xét cả hai khi đánh giá an toàn giao dịch.')
replace('Khối nguồn gồm bộ chuyển đổi nguồn', 'Nguồn 12 V DC cấp cho nhánh khóa và module hạ áp 5 V. Nhánh 5 V cấp VIN của ESP32 và GM65; mức 3,3 V từ board cấp các ngoại vi tương ứng theo sơ đồ. Tất cả dùng GND chung. Việc tách nhánh và thêm tụ lọc nhằm hạn chế nhiễu do đóng cắt tải, nhưng hiệu quả cần được đo khi khóa hoạt động; bản sơ đồ không tự chứng minh đã loại bỏ sụt áp hay khởi động lại vi điều khiển.')
replace('Để máy chủ nhận biết bản tin đến từ đâu', 'Định danh firmware hiện tại là Tu_1, dùng làm client_id và tiền tố topic ptit/Tu_1/. Backend ánh xạ Tu_1 sang mã cơ sở dữ liệu LOCKER_HN_01 qua mqtt.locker.id.map. Những tên TU_01 trong sơ đồ chỉ là ký hiệu minh họa cho tủ vật lý. Bản tin trạng thái/sự kiện mang locker_id; lệnh nhận dạng tủ bằng topic. commandId được backend tạo để ghi nhật ký nhưng chưa được truyền trong payload mở khóa; firmware chưa chống lặp bằng commandId hoặc gửi ACK gắn mã lệnh.')
replace('Mỗi ngăn có một bộ cân độc lập', 'Mỗi ngăn có loadcell nối HX711 qua E+, E− và A+, A− theo sơ đồ module được dùng. E− là đường hồi kích thích cầu đo; quan hệ giữa E− và GND phụ thuộc module nên phải kiểm tra tài liệu và phép đo thông mạch, không khẳng định luôn cách ly. HX711 ngăn 1 dùng DT GPIO36, SCK GPIO32; ngăn 2 dùng DT GPIO39, SCK GPIO33. Hai bộ có đường riêng nhưng firmware đọc lần lượt trong cùng sensor_task, không phải hai tác vụ đo song song.')
replace('Bảng compartments lưu trạng thái sử dụng', 'compartments lưu trạng thái EMPTY, RESERVED, OCCUPIED hoặc OUT_OF_SERVICE; cỡ ngăn; trạng thái cửa; khối lượng và ir_detected. Backend dùng cân kết hợp IR khi chốt phiên gửi/nhận, nên IR không chỉ là trường truy vết. locker_slot_schedules lưu sức chứa theo ngày và version. Trạng thái ngăn là kết quả nghiệp vụ, cần được phân biệt với tín hiệu vật lý và thời điểm đo.')
replace('Bảng orders ghi lại toàn bộ vòng đời', 'orders lưu bưu kiện, ngăn được gán, thời điểm giữ chỗ và các mốc gửi/nhận. Ngoài PENDING, DEPOSITED, COMPLETED, OVERDUE và CANCELLED, code còn sử dụng PENDING_OPENED và PICKUP_OPENED cho phiên đang thao tác. reserve_expires_at là hạn giữ chỗ riêng của đơn. pickup_credentials có hạn mã nhận expired_at và hạn OTP riêng otp_expired_at; OTP cấp lại có hạn tối đa năm phút và không vượt hạn mã nhận. Chính sách expiry_deadline hiện chưa đồng nhất ở mọi nhánh: nhánh MQTT deposit_success có đặt thời điểm hiện tại cộng hai ngày. Vì vậy cần chốt một chính sách lưu kho và kiểm thử các đường xử lý trước khi công bố hạn duy nhất.')
replace('Ba bảng nhật ký tách dữ liệu vận hành', 'command_logs ghi ý định phát lệnh, mã lệnh nội bộ, người kích hoạt, đơn liên quan và thời điểm gửi. device_events lưu dữ liệu/sự kiện nhận từ thiết bị; locker_maintenance_logs lưu thao tác bật/tắt bảo trì của quản trị viên. Có bản ghi SENT hoặc publish được chấp nhận chưa đồng nghĩa cửa vật lý đã mở; chưa có ACK tương quan commandId trong firmware. users và auth_sessions phục vụ tài khoản/phiên; notifications lưu thông báo nghiệp vụ. Nhật ký phải được đối chiếu với cảm biến và phiên, thay vì coi là bằng chứng tự đủ về thành công.')
replace('Để hai yêu cầu đồng thời không cùng đặt', 'Thiết kế đồng thời sử dụng cả version trong entity LockerSlotSchedule và truy vấn khóa bi quan PESSIMISTIC_WRITE khi lấy bản ghi sức chứa cho checkout. Cần phân biệt khóa bản ghi sức chứa theo ngày với việc cấp ngăn vật lý cụ thể. @Transactional bao phủ các thao tác cơ sở dữ liệu tương ứng, không tự tạo giao dịch nguyên tử với MQTT hoặc phần cứng. Khả năng chống cấp trùng cần được kiểm tra bằng hai yêu cầu đồng thời và đối chiếu số đơn, ngăn, available_slots sau thử nghiệm [6].')
replace('Về trạng thái, dữ liệu được tách thành', 'Hệ thống tách trạng thái đơn, trạng thái ngăn, tín hiệu cửa/cân/IR và kết nối tủ. Phiên PENDING_OPENED hoặc PICKUP_OPENED giúp liên hệ dữ liệu cảm biến với thao tác đang diễn ra; các nhánh MQTT tương thích cũ vẫn có hành vi khác. Khi thiếu phản hồi hoặc dữ liệu mới, không được suy từ SENT thành thành công. Những giới hạn về ACK, chống lặp và phục hồi sau mất điện được tổng hợp ở mục 2.6.5 và đưa vào kiểm thử ở Chương 3.')
replace('Vì có sử dụng chân Touch_IRQ', 'Driver XPT2046 cung cấp dữ liệu chạm cho callback đọc đầu vào của LVGL. Tác vụ LVGL gọi lv_timer_handler và xử lý các sự kiện nút như LV_EVENT_CLICKED. Callback quét mã đổi màn hình và bật scan_enabled; logic này không chạy toàn bộ trong ISR Touch_IRQ. Các tác vụ khác cập nhật giao diện qua khóa lvgl_api_lock để tránh truy cập đồng thời không an toàn [14].')
replace('Tác vụ đọc dữ liệu nối tiếp (uart_read_task', 'Tác vụ uart_read_task (tên tạo tác vụ uart_echo_task) đọc chuỗi QR/mã vạch từ UART2 rồi đưa vào qr_queue. Queue hiện có mười phần tử, mỗi phần tử 64 byte; chuỗi được lưu tối đa 63 ký tự cộng ký tự kết thúc. Tác vụ có stack 3072 byte và priority 3. OTP được nhập trên màn hình, còn phản hồi backend được nhận qua MQTT. Giới hạn chiều dài và cách tách khung UART cần được tính đến khi thử mã dài hoặc quét liên tiếp.')
replace('Tác vụ điều phối nghiệp vụ (business_logic_task', 'business_logic_task nhận chuỗi từ qr_queue và kiểm tra scan_enabled. Theo ngữ cảnh giao diện, chuỗi được gửi tới qr/shipper, qr/order hoặc qr/receive; yêu cầu xác minh để thu hồi kèm action=reclaim. Khi xử lý xong, cờ quét được tắt. Tác vụ không tự xác thực nội dung mã. Stack cấu hình 4096 byte và priority 2 là thông số triển khai; chưa có số đo stack còn dư để kết luận đây là cấu hình tối ưu.')
replace('Tác vụ thu thập dữ liệu cảm biến (sensor_task', 'sensor_task đọc MC-38, IR và từng HX711, cập nhật trạng thái hai ngăn rồi trễ 500 ms. Chu kỳ thực còn phụ thuộc thời gian chờ HX711. Sau tare, firmware lấy trị tuyệt đối chênh lệch ADC chia hệ số 430,6667 số đếm/g; khối lượng dưới 5 g được đưa về 0. has_item là IR phát hiện hoặc cân đạt từ 5 g. Bản tin chỉ phát khi has_item, ir_detected hoặc door_closed đổi, hoặc có cờ ép gửi; thay đổi khối lượng đơn thuần không tự tạo bản tin mới.')
replace('Trong quá trình vận hành, tác vụ sensor_task chỉ gửi', 'Khi thoát bảo trì, force_compartment_status_publish được bật để gửi lại ảnh trạng thái của ngăn nếu MQTT đang kết nối. Payload gồm has_item, ir_detected, door_closed và weight; lớp MQTT thêm locker_id. Giá trị trả về publish_result >= 0 cho biết lời gọi publish được thư viện chấp nhận, chưa chứng minh backend đã xử lý/lưu dữ liệu. Cờ ép gửi hiện được xóa sau lời gọi đó. Sau reconnect thông thường, firmware chưa ép gửi mọi ngăn nếu các biến so sánh không đổi; do đó chưa bảo đảm đồng bộ toàn bộ trạng thái sau mọi lần mất kết nối.')
replace('Quy trình thứ nhất là gửi hàng vào tủ.', 'Nhân viên lấy QR định danh trên web qua API của ShipperController. Tại tủ, GM65 đọc QR và ESP32 publish qr/shipper; backend xác minh rồi publish verified/shipper. Mã vận đơn được gửi tiếp qua qr/order. Những API như /token/verify và /deposit phục vụ đường HTTP của web, không phải lời gọi trực tiếp từ firmware hiện tại. Cả hai đường cùng sử dụng lớp nghiệp vụ nhưng cần thử riêng để kiểm tra việc chốt đơn theo cửa và hàng.')
replace('Tại tủ, khách xác thực bằng mã OTP', 'Khách chọn phương thức trên màn hình tủ: OTP được nhập bằng bàn phím cảm ứng, QR được GM65 đọc. ESP32 gửi dữ liệu qua các topic nhận hàng để backend xác minh. Trên web, các API /api/pickup/verify và /api/pickup/request-otp phục vụ thao tác HTTP có xác thực. Hạn OTP và hạn QR được phân biệt: xin OTP mới không được vô tình rút ngắn hạn QR; OTP mới không được sống lâu hơn hạn nhận chung.')
replace('Vòng đời của một đơn gồm các trạng thái', 'Vòng đời đơn được biểu diễn bằng PENDING, PENDING_OPENED, DEPOSITED, PICKUP_OPENED, COMPLETED, OVERDUE và CANCELLED theo các nhánh mã nguồn. PENDING_OPENED ghi phiên gửi đang mở; PICKUP_OPENED ghi phiên nhận đang chờ cảm biến. Khi đóng cửa còn hàng, phiên nhận có thể quay về DEPOSITED để cho phép nhận lại. Chuyển trạng thái cần kiểm tra phiên, ngăn và dữ liệu mới; các nhánh tương thích MQTT cũ phải được đánh giá riêng, không mặc định có cùng điều kiện chốt.')
replace('Luồng MQTT được xây dựng theo mô hình', 'Firmware hiện dùng tiền tố ptit/{id}/ cho cả chiều gửi và nhận. Backend subscribe ptit/#, phân tích đường dẫn và locker_id, ánh xạ thiết bị sang mã CSDL. Uplink nghiệp vụ dùng JSON; downlink xác minh/mở khóa dùng chuỗi thuần ngắn. Backend còn nhận topic phẳng cũ và có thể phát downlink legacy theo cấu hình. Hợp đồng hiện tại được trình bày trong Bảng 2.8; topic cũ chỉ là lớp tương thích, không phải mẫu cho thiết bị mới.')
replace('Bản tin sử dụng QoS 1 để giảm rủi ro', 'Bản tin nghiệp vụ dùng QoS 1 nên có thể đến lặp. Heartbeat ONLINE/OFFLINE dùng retain, LWT và chu kỳ ONLINE 30 giây; lệnh mở khóa không nên retained. Backend có hàng đợi publish bất đồng bộ một luồng và giới hạn 1000 phần tử; chấp nhận vào hàng đợi chưa chứng minh khóa đã mở. File emqx_acl.conf là cấu hình mẫu cho broker quản trị được; mẫu hiện còn topic/client ID cũ, chưa chứng minh broker công cộng áp dụng ACL cho Tu_1. Trước triển khai cần cập nhật ACL theo từng thiết bị, tài khoản riêng và thử quyền bị từ chối. TLS và phân quyền topic là hai lớp kiểm soát khác nhau.')
replace('Shipper bắt đầu phiên gửi sau khi xác thực', 'Nhánh có đặt trước: nhân viên quét QR định danh và mã vận đơn; backend kiểm tra dữ liệu rồi phát tới ptit/{id}/locker/open với payload <idx>,deposit, trong đó idx bắt đầu từ 0. Firmware kích khóa điện trong một giây và theo dõi cửa, cân, IR. Nhánh không đặt trước: sau verified/order=0, màn hình liệt kê ngăn khả dụng; shipper chọn ngăn, firmware kiểm tra trạng thái cục bộ, mở ngay rồi publish locker/select_compartment chứa compartment, qr và locker_id. Nếu publish thất bại sau khi mở, backend có thể chưa ghi nhận lựa chọn; đây là giới hạn cần kiểm thử.')
replace('Phiên gửi chỉ hoàn tất khi cửa đã đóng', 'Trong luồng dùng trạng thái cảm biến, backend chốt phiên PENDING_OPENED khi cửa đóng và cân hoặc IR xác nhận có hàng. Firmware chờ cố định khoảng một giây sau phát hiện đóng cửa trước khi phát sự kiện gửi; đây không phải phép kiểm tra phương sai hay ổn định nhiều mẫu. Backend cũng có nhánh deposit_success tương thích cũ. Cần đối chiếu thứ tự status/event và trạng thái đơn để không ghi nhận thành công sớm hoặc hai lần.')
replace('Phiên nhận không kết thúc ngay khi đóng cửa', 'Ở luồng PICKUP_OPENED, backend chờ door_closed=true rồi dùng cân và IR để chốt: còn hàng thì trở về DEPOSITED/OCCUPIED; hết hàng thì COMPLETED/EMPTY và đánh dấu mã đã dùng. Firmware có thể phát pickup_success khi ngăn trống ổn định khoảng một giây trong lúc cửa còn mở. Backend không dùng sự kiện đó để chốt phiên PICKUP_OPENED theo cùng cách với nhánh cũ; do đó báo cáo phân biệt hàng đã rời ngăn với hoàn tất giao dịch. Việc đồng nhất các nhánh được đưa vào danh sách cần hoàn thiện.')
replace('Khi tủ mất kết nối, dữ liệu heartbeat', 'Mất kết nối được nhận diện bằng LWT và tuổi lastHeartbeat, nhưng trạng thái trong CSDL và trạng thái suy ra trên từng giao diện có thể khác nhau. Firmware chưa lưu bền phiên đang chờ gửi/nhận hay event chưa được backend xác nhận; reconnect không bảo đảm khôi phục mọi giao dịch. Backend phát lại retained state và bảo trì, nhưng firmware không subscribe mọi topic state do backend phát. Cần thử reconnect khi ngăn không đổi trạng thái và khi đang giao dịch, đồng thời giữ nhãn dữ liệu cũ cho đến khi có số liệu mới.')
replace('Về phân chia trách nhiệm, ESP32 nhận lệnh', 'ESP32 thu nhận mã, xử lý giao diện, điều khiển khóa và tạo sự kiện theo cảm biến; backend xác thực người dùng và quản lý trạng thái đơn. Firmware vẫn có quyết định cục bộ về ngăn khả dụng và sự kiện gửi/nhận. Nhánh chọn ngăn trực tiếp có thể mở trước khi backend nhận thông tin lựa chọn, nên không mô tả thiết bị chỉ thực thi lệnh hoặc không thể bỏ qua mọi điều kiện máy chủ.')
replace('Các khối phần cứng được lắp vào mẫu tủ', 'Tích hợp bắt đầu bằng kiểm tra từng đường nguồn và GPIO khi chưa gắn tải, sau đó thử màn hình, đầu đọc, cân, IR và khóa riêng. Khi ghép hệ thống, cần ghi lại định danh thiết bị, broker, phiên bản mã nguồn và hệ số cân. Khóa ở mức điều khiển cao một giây rồi về thấp; trạng thái cửa do MC-38 xác nhận. Việc đánh giá lọc nhiễu phải dựa trên thuật toán cụ thể và số liệu thử, không mặc định mọi tín hiệu đã được lọc ổn định.')
replace('Luồng tích hợp toàn hệ thống đi qua', 'Dữ liệu đi từ ESP32 qua broker, backend và CSDL tới API và React; điều khiển theo chiều ngược lại. Topic và payload hiện nhận dạng được tủ/ngăn nhưng không phải mọi bản tin đều chứa mã đơn, mã phiên hay commandId. Backend đối chiếu sự kiện với đơn đang ở trạng thái phù hợp. Muốn chống sự kiện cũ hoặc trùng một cách rõ ràng cần bổ sung mã phiên, số thứ tự và ACK bền vững trong tương lai.')
replace('Giải pháp cũng chuẩn bị nền tảng', 'Dữ liệu tủ và ngăn do backend cung cấp là đầu vào cho bản đồ ở Chương 3. Cách dùng nguồn chung giúp giảm việc duy trì dữ liệu nghiệp vụ riêng tại frontend, nhưng độ mới của bản đồ vẫn phụ thuộc chu kỳ lấy dữ liệu, kết nối và logic suy trạng thái. Khả năng mở rộng mới được khảo sát bằng danh mục tủ ảo; chưa thay thế thử nghiệm với nhiều tủ vật lý đồng thời.')

# Chapter 3: distinguish actual UI refresh and health semantics.
replace('Với quản trị viên và nhân viên giao hàng, mức độ', 'Giao diện quản trị sử dụng getLockerHealth để suy mức hoạt động từ lastHeartbeat: tuổi không quá năm phút là mới, trên năm phút đến một giờ là không rõ, trên một giờ hoặc không có tín hiệu là cũ/chưa có tín hiệu. Tủ ảo được xét trước và gắn nhãn riêng. Đây là ngưỡng hiển thị trong frontend, không phải chu kỳ heartbeat 30 giây hay đảm bảo phát hiện đứt mạng trong 30 giây. Marker sức chứa và chỉ báo tuổi dữ liệu có thể theo logic khác nhau; cần thử tính nhất quán giữa các màn hình.')
replace('Thao tác đặt ngăn và nhận hàng vẫn phải', 'Mọi yêu cầu đặt ngăn hoặc nhận hàng, kể cả HTTP được tạo thủ công, phải qua xác thực, phân quyền và service nghiệp vụ trên máy chủ. Việc ẩn nút ở frontend chỉ hỗ trợ trải nghiệm, không ngăn được client gọi API. Cần kiểm thử thiếu token, token hết hạn, sai vai trò và truy cập đơn của người khác; mã phản hồi và dữ liệu trả về là căn cứ đánh giá.')
replace('Nhân viên giao hàng có màn hình lộ trình riêng', 'Màn hình lộ trình shipper gom các tủ cần giao rồi sắp thứ tự theo chiến lược láng giềng gần nhất dựa trên Haversine. OSRM tính đường bộ cho thứ tự đó, không tối ưu lại toàn bộ thứ tự thăm. Chiến lược tham lam dễ triển khai với bộ dữ liệu nhỏ nhưng không bảo đảm tuyến ngắn nhất hay một tỷ lệ sai lệch cố định. Nhóm cần so sánh với thứ tự gốc hoặc phương án tham chiếu trước khi kết luận hiệu quả.')
replace('Khi xem chi tiết một tủ, mô hình trực quan', 'Mô hình hai ngăn hiển thị trạng thái và số liệu gần nhất do API trả về. Khối lượng lưu theo gram được đổi sang kg ở vị trí hiển thị tương ứng. Dữ liệu không được coi là thời gian thực liên tục: trạng thái cảm biến được gửi theo điều kiện thay đổi và frontend cập nhật theo từng đường tải dữ liệu. Thời điểm cập nhật và cảnh báo dữ liệu cũ cần đi cùng hình trực quan.')
replace('Khi tủ kết nối lại, máy chủ nhận tín hiệu mới', 'Sau reconnect, heartbeat mới chứng minh client đang liên lạc, chưa chứng minh toàn bộ cảm biến và giao dịch đã đồng bộ. Bản tin trạng thái mới được xử lý theo ngăn/phiên, nhưng firmware chưa ép gửi mọi ngăn sau reconnect thông thường và chưa khôi phục phiên từ bộ nhớ bền. Do đó đây là cơ chế phục hồi từng phần; thử nghiệm phải phân biệt reconnect MQTT, refresh bản đồ và khôi phục giao dịch dang dở.')
replace('Tiêu chí đánh giá gồm tỷ lệ kịch bản đạt', 'Bản tham khảo này chưa có bộ log và số liệu đo đủ để công bố tỷ lệ đạt, độ chính xác cân hoặc độ trễ hệ thống. Mục này trình bày phương pháp và biểu mẫu thử nghiệm, không phải kết quả đo đã hoàn thành. Nhóm cần chạy các kịch bản, lưu bằng chứng và điền kết quả thực tế trước khi nộp báo cáo. Kịch bản chưa chạy ghi “Chưa đo”, không quy đổi thành đạt.')
replace('Báo cáo phân biệt kết quả của tủ vật lý', 'Tỷ lệ đạt được tính bằng số lượt đạt chia số lượt đã thực hiện hợp lệ; đồng thời công bố số lượt chưa chạy. Với độ trễ, ghi riêng số mẫu, trung bình, trung vị, giá trị lớn nhất và điều kiện mạng. Độ trễ cảm biến–web phải được đo từ mốc tác động vật lý đến giao diện hiển thị, còn thời gian API chỉ đo vòng HTTP. Không dùng kết quả từ tủ ảo để kết luận độ tin cậy cảm biến hoặc phần cứng.')
replace('Hạn chế hiện tại gồm sự phụ thuộc', 'Hạn chế gồm một tủ vật lý, dịch vụ tile/OSRM bên ngoài, broker công cộng và cập nhật giao diện chưa đồng nhất theo thời gian. Phân tích mã nguồn cho thấy nhu cầu hoàn thiện ACK/chống lặp, đồng bộ toàn bộ sau reconnect, chính sách hạn nhận và thống nhất phiên gửi/nhận. Kết quả đo còn thiếu không được thay bằng nhận xét thành công định tính. Chương đánh giá chỉ có thể kết luận mức đáp ứng sau khi điền đầy đủ bảng thử nghiệm.')
replace('Đồ án đã hoàn thiện hệ thống tủ giao nhận', 'Đồ án xây dựng mô hình tủ giao nhận ứng dụng IoT gồm firmware ESP32, backend Spring Boot, MySQL và giao diện React tích hợp Leaflet. Phần nhúng đã có driver đầu đọc GM65 qua UART, màn hình ILI9341/XPT2046 với LVGL, cảm biến MC-38, loadcell/HX711, IR, khóa điện và cảnh báo cửa mở lâu. OTP được nhập trên màn hình cảm ứng; giao tiếp thiết bị dùng MQTT qua TLS, heartbeat và LWT. Nội dung báo cáo mô tả được các thành phần và luồng dữ liệu trong mã nguồn, còn mức độ vận hành đúng cần được chứng minh bằng thử nghiệm.')
replace('Hệ thống đảm bảo quản lý tài nguyên', 'Đóng góp của mô hình là kết nối dữ liệu ngăn tủ với nghiệp vụ và bản đồ trên cùng cơ sở dữ liệu, đồng thời phân biệt dữ liệu vật lý với điểm tủ ảo. Bản hiện tại còn các giới hạn tích hợp và chưa có số liệu đủ để khẳng định độ tin cậy, hiệu quả vận hành hoặc khả năng triển khai trên diện rộng. Nhóm cần hoàn thiện những điểm nêu ở mục 2.6.5 và cung cấp kết quả đo theo mục 3.6 trước khi kết luận đạt các yêu cầu.')

# Fix overly absolute or inaccurate one-off statements while preserving existing material.
for p in allp():
    t=text(p)
    if not t:continue
    t=t.replace('HX71, IR','HX711, cảm biến IR').replace('kênh PIRF9540N','kênh P IRF9540N')
    t=t.replace('nhận hang','nhận hàng').replace('khách hang','khách hàng').replace('người dung','người dùng')
    t=t.replace('Khỏi tạo','Khởi tạo').replace('Esspressif','Espressif').replace('Etity','Entity')
    t=t.replace('phiêngiao','phiên giao').replace('nhận dạngi','nhận dạng').replace('Maintance','Maintenance').replace('maintance-logs','maintenance-logs')
    t=t.replace('Locker_maintaince_logs','Locker_maintenance_logs').replace('giao trình gợi ý','lộ trình gợi ý')
    t=t.replace(' êu cầu',' Yêu cầu').replace('êu cầu có thể','Yêu cầu có thể')
    t=re.sub(r'\s+\.', '.', t)
    # Route generic placeholder citations to actual appropriate sources or remove project assertions.
    if '[x]' in t:
        if 'MC-38' in t or 'hồng ngoại' in t:t=t.replace('[x]','[2]')
        elif any(s in t for s in ['bản đồ','tọa độ','marker','OpenStreetMap','Leaflet']):t=t.replace('[x]','[8]')
        else:t=t.replace('[x]','')
    # Old [11] mistakenly cited a loadcell guide for HTTP.
    if 'HTTP' in t and '[11]' in t:t=t.replace('[11]','[12]')
    if t!=text(p):write(p,t)

# Source references: concrete technical resources; preserve supplied GM65 bibliographic identity.
replace('[3] OASIS, MQTT Version', '[3] OASIS. MQTT Version 3.1.1. OASIS Standard, 2014. https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html')
replace('[10] Alldatasheet', '[10] AVIA Semiconductor. HX711 24-Bit Analog-to-Digital Converter for Weigh Scales. Datasheet. Bản lưu: https://cdn.sparkfun.com/datasheets/Sensors/ForceFlex/hx711_english.pdf')
replace('[11] SparkFun', '[11] SparkFun Electronics. Load Cell Amplifier HX711 Breakout Hookup Guide. https://learn.sparkfun.com/tutorials/load-cell-amplifier-hx711-breakout-hookup-guide/all')
replace('Wikipedia tiếng Việt, Hypertext', '[12] R. Fielding, M. Nottingham, J. Reschke. HTTP Semantics. RFC 9110, IETF, 2022. https://www.rfc-editor.org/rfc/rfc9110')
refs=[
'[13] R. T. Fielding. Architectural Styles and the Design of Network-based Software Architectures. Doctoral dissertation, University of California, Irvine, 2000. https://ics.uci.edu/~fielding/pubs/dissertation/top.htm',
'[14] LVGL. Documentation 9.x. https://docs.lvgl.io/9.0/',
'[15] Project OSRM. HTTP API Documentation. https://project-osrm.org/docs/v5.24.0/api/',
'[16] Google Maps Platform. Terms of Service. https://cloud.google.com/maps-platform/terms',
'[17] OpenStreetMap Foundation. Copyright and License. https://www.openstreetmap.org/copyright',
'[18] Nhóm thực hiện. Mã nguồn firmware ESP32, backend Spring Boot, frontend React và schema.sql trong bộ dự án khảo sát ngày 22 tháng 11 năm 2026. Tài liệu nội bộ; chưa xác định mã commit phát hành.',
]
refanchor=[p for p in allp() if text(p).startswith('[12] R. Fielding')][0]
for r in refs:refanchor=para_after(refanchor,r)

# Existing illustrations retained, with local notes where screenshots cannot certify corrected behavior.
for prefix,note in [
('Hình 2. 15.', 'Thời gian kích khóa trong mã nguồn hiện tại là 1000 ms; chú thích khác thời gian trong ảnh mã nguồn cần được hiểu theo giá trị thực thi này.'),
('Hình 2. 26.', 'Lưu đồ được giữ từ bản gốc để đối chiếu. Điều kiện chốt giữa status và event cần đọc cùng phần giới hạn tích hợp; hình không phải bằng chứng đã thử thành công.'),
('Hình 2. 35.', 'Quy trình đầy đủ gồm cả nhánh không đặt trước trình bày trong mục 2.6.2; ảnh lưu đồ gốc chưa thay thế bảng điều kiện và các giới hạn đã nêu.'),
('Hình 2. 36.', 'Cần phân biệt sự kiện pickup_success ở firmware khi cửa mở với chốt phiên PICKUP_OPENED khi cửa đóng ở backend.'),
('Hình 3. 7.', 'Ảnh MQTTX chỉ chứng minh bản tin tại thời điểm chụp; cần log có mốc thời gian và kịch bản để kết luận tỷ lệ đạt hoặc độ trễ.')]:
    ps=[p for p in allp() if text(p).startswith(prefix) and not p.style.name.lower().startswith('toc')]
    # Ignore cached list-of-figures paragraphs by requiring a short caption or original style.
    if ps:para_after(ps[-1],note)

# Insert substantive design tables in relevant sections.
anchor=[p for p in allp() if text(p)=='2.1.4. Yêu cầu phi chức năng'][-1]
pre=anchor.insert_paragraph_before('Bảng 2.6. Yêu cầu và căn cứ kiểm chứng bổ sung')
table_after(pre,['Mã','Yêu cầu','Căn cứ kiểm chứng'],[
('FR01','Xác thực nhân viên trước gửi hàng','QR đúng/sai; phản hồi MQTT và màn hình'),
('FR02','Nhận bằng QR hoặc OTP đúng quyền','Mã sai, hết hạn, dùng lại và khác chủ đơn'),
('FR03','Gửi có hàng và đóng cửa','MC-38, cân/IR, đơn và ngăn tương ứng'),
('FR04','Nhận xong không giải phóng nhầm ngăn','PICKUP_OPENED; trường hợp còn hàng'),
('FR05','Quản lý bảo trì tủ/ngăn','Quyền admin, retained maintenance và nhật ký'),
('FR06','Tra cứu vị trí và tuyến','Tọa độ, lọc, OSRM và nhãn dự phòng'),
('NFR01','Không cấp quá sức chứa đồng thời','Hai yêu cầu tranh chấp; đối chiếu DB'),
('NFR02','Nhận biết dữ liệu cũ/mất kết nối','LWT, tuổi heartbeat, refresh từng màn hình'),
('NFR03','Không suy thành công từ lời gọi publish','Log gửi, cảm biến, trạng thái phiên tách biệt'),
('NFR04','Phục hồi có kiểm soát sau gián đoạn','Reconnect/mất điện; ghi giới hạn chưa hỗ trợ'),
],[1.5,6.4,7.0])

anchor=[p for p in allp() if text(p).startswith('Bảng 2. 2. Bảng chân')][-1]
para_after(anchor,'Bổ sung đấu nối IR: cảm biến ngăn 1 nối GPIO5, ngăn 2 nối GPIO15; mức LOW biểu diễn phát hiện vật. Hai chân này liên quan cấu hình khởi động ESP32 nên cần thử khởi động khi đầu ra cảm biến ở cả hai mức. Model và mức điện áp đầu ra module cần được xác nhận trên linh kiện thực tế.')
anchor=[p for p in allp() if text(p).startswith('Đối với HX711, cấu hình')][-1]
para_after(anchor,'Hiệu chuẩn hiện tại: offset là trung bình mười mẫu không tải; m = |raw − offset|/430,6667, với m tính bằng gram. Giá trị dưới 5 g đưa về 0. Cần tare khi ngăn không tải; khởi động lại lúc có hàng có thể đưa tải đó vào offset. Hệ số chung cho hai cân chưa thay thế hiệu chuẩn từng ngăn. Timeout HX711 một giây, vòng cảm biến trễ 500 ms và chờ đóng cửa một giây là thông số danh định, không phải độ chính xác hay độ trễ đã đo.')

anchor=[p for p in allp() if text(p).startswith('2.5.1.2. Phân chia tác vụ')][-1]
caption=para_after(anchor,'Bảng 2.7. Cấu hình tác vụ của firmware khảo sát')
table_after(caption,['Tác vụ','Stack byte','Ưu tiên','Cách thực hiện'],[
('LVGL','7168','2','lv_timer_handler; khóa API giao diện'),
('UART','3072','3','Đọc UART2; gửi queue tối đa 10 phần tử'),
('sensor_task','4096','3','Đọc hai ngăn lần lượt; trễ 500 ms'),
('warning_task','3072','2','Trễ 500 ms; cảnh báo 60 chu kỳ'),
('event_handler_task','3072','2','Trễ 100 ms; theo dõi cửa và phiên'),
('business_logic_task','4096','2','Chờ qr_queue; gửi topic theo ngữ cảnh'),
('mqtt_heartbeat','2048','1','ONLINE mỗi 30 giây khi kết nối'),
],[4.3,2.0,1.5,7.1])

anchor=[p for p in allp() if text(p).startswith('Firmware hiện dùng tiền tố')][-1]
cap=para_after(anchor,'Bảng 2.8. Hợp đồng MQTT hiện tại và quy ước chỉ số')
table_after(cap,['Đường dẫn sau ptit/{id}/','Chiều và payload','QoS và retain'],[
('status','Tủ → backend; ONLINE/OFFLINE','1; có retain, LWT'),
('qr/shipper; qr/order; qr/receive','Tủ → backend; JSON qr và locker_id','1; không retain'),
('receive/phone; receive/method; receive/otp','Tủ → backend; phone/method/otp và locker_id','1; không retain'),
('compartment/N/status','Tủ → backend; has_item, ir_detected, door_closed, weight','1; không retain; N từ 1'),
('compartment/N/event','Tủ → backend; status, compartment và dữ liệu liên quan','1; không retain; N từ 1'),
('locker/select_compartment','Tủ → backend; compartment, qr, locker_id','1; compartment từ 0'),
('locker/open','Backend → tủ; idx,deposit hoặc idx,pickup','1; không retain; idx từ 0'),
('verified/shipper; verified/order; verified/customer','Backend → tủ; kết quả chuỗi ngắn','1; không retain'),
('verified/qr_otp/failed','Backend → tủ; -1','1; không retain'),
('maintenance/locker; maintenance/compartment','Backend → tủ; 1/0 hoặc idx,state','1; retained theo cấu hình'),
],[5.1,7.1,2.7])

anchor=[p for p in allp() if text(p).startswith('Mất kết nối được nhận diện')][-1]
cap=para_after(anchor,'Bảng 2.9. Giới hạn tích hợp cần hoàn thiện trước khi đánh giá vận hành')
table_after(cap,['Vấn đề','Hiện trạng quan sát từ mã nguồn','Hướng hoàn thiện'],[
('Ngưỡng cân','Firmware >= 5 g; một số nhánh backend > 5 g','Thống nhất ngưỡng; thử sát biên'),
('Thu hồi','Firmware hỗ trợ reclaim; publishCommand chọn deposit/pickup','Thống nhất mode và xử lý event; thử toàn luồng'),
('ACK/chống lặp','commandId chỉ ở backend; firmware không xác nhận theo mã','Đưa command/session ID vào hợp đồng; lưu và chống lặp'),
('Reconnect','Không ép full snapshot sau mọi reconnect; phiên chỉ ở RAM','Snapshot có phiên bản và khôi phục phiên có kiểm soát'),
('Hạn nhận','Các nhánh chưa dùng cùng phép tính expiry_deadline','Một chính sách, cùng service tính hạn và test'),
('Gửi không đặt trước','Có thể mở trước khi backend nhận lựa chọn','Cấp ngăn có xác nhận hoặc cơ chế bù khi publish lỗi'),
('Bảo mật triển khai','TLS có; ACL mẫu và HTTPS chưa được chứng minh vận hành','Broker riêng, ACL theo ID và HTTPS có bằng chứng'),
],[2.9,6.3,5.7])

# Replace missing model photograph with an honest completion item.
replace('(Chèn ảnh mô hình vào đây)', 'Hạng mục cần bổ sung trước khi nộp: ảnh mô hình thật ở trạng thái đóng/mở và ảnh bố trí điện, có thước kích thước hoặc bản vẽ kích thước. Chưa có ảnh mô hình hoàn chỉnh được xác nhận trong tài liệu nguồn; không dùng ảnh minh họa để thay bằng chứng chế tạo.')
for p in allp():
    if 'Hình 2.x' in text(p):write(p,text(p).replace('Mẫu tủ hoàn chỉnh được thể hiện trong Hình 2.x.','Ảnh mô hình và bản vẽ kích thước cần được bổ sung sau khi xác nhận cấu hình lắp ráp cuối cùng.'))

# Move existing status table into the section that actually introduces it.
for tab in doc.tables:
    if 'Thứ tự' in tab.cell(0,0).text and any('Bảo trì' in c.text for row in tab.rows for c in row.cells):
        dest=[p for p in allp() if text(p).startswith('Tình trạng hiển thị trên marker')][-1]
        dest._p.addnext(tab._tbl)
        oldcap=[p for p in allp() if text(p).startswith('Bảng 3. 1.')][-1]
        tab._tbl.addnext(oldcap._p)
        break

# Measurement framework and explicit unmeasured status, not invented outcomes.
anchor=[p for p in allp() if text(p).startswith('Bản tham khảo này chưa có bộ log')][-1]
cap=para_after(anchor,'Bảng 3.2. Kịch bản kiểm thử và bằng chứng cần thu thập')
tests=[
('T01','FR01','QR nhân viên đúng/sai','Đúng chuyển bước; sai từ chối'),
('T02','FR03','Gửi đơn đã đặt trước, có hàng','Đúng ngăn; đóng cửa; DEPOSITED/OCCUPIED'),
('T03','FR03','Gửi không đặt trước; ngăn khả dụng','Lựa chọn và bản ghi backend thống nhất'),
('T04','FR03','Đóng cửa không bỏ hàng','Không hoàn tất; không chiếm ngăn vô ích'),
('T05','FR03','Hàng nhẹ, tối màu, lệch vùng IR','Ghi cân, IR, kết luận; phân tích sai nhận biết'),
('T06','FR02/04','Nhận QR/OTP đúng, sai, hết hạn, dùng lại','Chỉ mã đúng quyền/hạn mở đúng ngăn'),
('T07','FR04','Đóng cửa nhưng chưa lấy hàng','Không COMPLETED; giữ ngăn có hàng'),
('T08','FR04','Lấy hàng lúc cửa mở rồi đóng','So sánh event sớm với chốt backend'),
('T09','FR05','Bảo trì toàn tủ và từng ngăn','Chặn đúng phạm vi; thoát bảo trì gửi trạng thái'),
('T10','NFR01','Hai yêu cầu tranh chấp chỗ cuối','Không overbook; DB nhất quán'),
('T11','NFR02/04','Ngắt mạng/reconnect khi ngăn không đổi','Phân biệt heartbeat với full snapshot'),
('T12','NFR03/04','Lặp lệnh, backend restart, ESP32 restart','Ghi giới hạn chống lặp và phục hồi'),
('T13','FR05','Thu hồi đơn quá hạn','Đối chiếu mode, cửa, hàng, đơn và event'),
('T14','FR06','Marker, tìm không dấu, lọc và tủ ảo','Khớp dữ liệu API; nhãn không gây hiểu nhầm'),
('T15','FR06','Định vị cho phép/từ chối; OSRM lỗi','Thông báo rõ; nhãn chim bay, không giả tuyến'),
('T16','NFR02','Dữ liệu cũ và refresh ở mọi vai trò','Trạng thái/tuổi dữ liệu nhất quán hoặc nêu lệch'),
]
table_after(cap,['Mã','Yêu cầu','Đầu vào và thao tác','Kết quả mong đợi'],tests,[1.0,1.8,5.5,6.6])
cap2=para_after(anchor,'Bảng 3.3. Biểu mẫu kết quả cần điền từ phép đo thực tế')
table_after(cap2,['Phép đo','Cách ghi nhận','Kết quả hiện có'],[
('Tỷ lệ đạt','Mã kịch bản; số lần; số đạt/lỗi; log kèm theo','Chưa đo'),
('Sai số cân từng ngăn','Vật chuẩn; m đo; |m đo − m chuẩn|; lặp nhiều lần','Chưa đo'),
('Độ trễ xác thực','Mốc gửi QR/OTP → phản hồi nhận; số mẫu','Chưa đo'),
('Độ trễ cảm biến–web','Mốc tác động vật lý → DB → giao diện; đồng bộ giờ','Chưa đo'),
('Mất kết nối','Ngắt tại đâu; LWT; tuổi heartbeat; lúc UI đổi','Chưa đo'),
('Nguồn và tải khóa','Điện áp thấp nhất khi khóa hoạt động; dòng tải','Chưa đo'),
('Đồng thời','Số client; chỗ trước/sau; mã phản hồi; đơn/ngăn','Chưa đo'),
],[3.2,8.1,3.6])

# Add reader note and detailed handoff appendix, separated from academic body.
opening=[p for p in allp() if text(p)=='PHẦN MỞ ĐẦU'][-1]
note=opening.insert_paragraph_before('GHI CHÚ CHO BẢN THAM KHẢO')
note.style='Heading 1'
note.insert_paragraph_before('')
para_after(note,'Bản này được biên tập từ DeCuong_V4 và đối chiếu mã nguồn tại thời điểm khảo sát. Các hình gốc được giữ để tiện tham khảo; ảnh chụp code/lưu đồ chưa được xem là chứng nhận chức năng đã thử thành công. Những mục ghi “Chưa đo” hoặc “cần bổ sung” là phần việc phải hoàn thiện bằng dữ liệu thật. Đây là bản tham khảo nội dung, không thay thế mẫu trình bày và yêu cầu nộp của khoa. Phụ lục 2 ghi các thay đổi và phần cần người thực hiện xác nhận.')

doc.add_page_break()
doc.add_heading('PHỤ LỤC 2 ĐỐI CHIẾU VÀ HOÀN THIỆN BẢN THAM KHẢO',level=1)
doc.add_paragraph('Phụ lục này hỗ trợ nhóm đối chiếu bản sao với bản gốc. Khi hoàn tất và được giảng viên hướng dẫn chấp thuận, có thể loại phần ghi chú biên tập khỏi bản nộp; giữ lại phần giới hạn kỹ thuật và kết quả đo trung thực trong chương chính.')
doc.add_heading('A Nội dung đã chỉnh',level=2)
for s in [
'Thống nhất tủ vật lý hai ngăn; dùng phạm vi một tủ thật và chín tủ ảo theo seeder, kèm yêu cầu xác nhận cơ sở dữ liệu thử nghiệm.',
'Sửa nhầm lẫn UART/OTP, ISR/LVGL, relay/MOSFET, mạch đệm/cách ly và đọc hai cân lần lượt.',
'Tách điều kiện nghiệp vụ khỏi hành vi hiện có; bổ sung PENDING_OPENED và PICKUP_OPENED; nêu ngưỡng cân, tare, status/event và nhánh không đặt trước.',
'Phân biệt TLS với ACL, HTTP local với HTTPS triển khai, command log với ACK thiết bị và QoS 1 với chống lặp ở ứng dụng.',
'Bổ sung bảng yêu cầu, tác vụ, MQTT, giới hạn tích hợp và biểu mẫu thử nghiệm. Chưa tạo kết quả đo thay cho người thực hiện.',
'Sửa thuật ngữ bản đồ: Leaflet, tile Google/OSM, OSRM, Haversine và tuyến tham lam; bỏ khẳng định tối ưu hoặc thời gian thực chưa được chứng minh.',
'Chuẩn hóa trích dẫn HTTP sang RFC 9110, MQTT sang 3.1.1 phù hợp thư viện Paho v3; bổ sung nguồn LVGL, OSRM, REST và giấy phép bản đồ.',
]:doc.add_paragraph(s,style='List Bullet')
doc.add_heading('B Những phần nhóm cần hoàn thiện',level=2)
for s in [
'Chốt phiên bản firmware/backend/frontend, mã commit và cơ sở dữ liệu dùng thử; xác nhận model IR, loadcell, MC-38, adapter và thông số module.',
'Đo dòng/áp nguồn; hiệu chuẩn riêng hai cân; thử hàng nhẹ, IR sai nhận biết và khởi động lại khi đang có hàng.',
'Sửa hoặc xác nhận thiết kế cho mode thu hồi, ngưỡng 5 g, chính sách expiry_deadline, ACK/chống lặp, đồng bộ reconnect và gửi không đặt trước. Không chỉ sửa lời văn để che mâu thuẫn code.',
'Vẽ lại lưu đồ/hình chụp code nếu nội dung trong ảnh khác phần đã chỉnh; ảnh gốc được bảo toàn trong bản sao này. Bổ sung nguồn ảnh bên ngoài và ghi rõ “nhóm xây dựng” cho sơ đồ tự vẽ.',
'Bổ sung ảnh mô hình thật, bản vẽ kích thước và ma trận yêu cầu–kịch bản–kết quả; điền bảng 3.3 bằng log và phép đo thực.',
'Kiểm tra điều khoản nguồn tile; không coi truy cập trực tiếp URL tile là được cấp phép chỉ vì dùng thử. Xác minh model/chứng chỉ và ACL ở broker do nhóm quản trị nếu triển khai.',
'Đối chiếu mẫu của khoa cho font, lề, lời cam đoan, nhận xét giảng viên, danh mục và thứ tự phần đầu; không tự tạo lời ký hoặc chứng nhận của người khác.',
]:doc.add_paragraph(s,style='List Bullet')
doc.add_heading('C Dấu vết mã nguồn chính',level=2)
for s in ['main/main.c; main/gui.c; main/display_touch.c; components/HX711; components/GM65; components/LOCK; components/my_mqtt; components/my_wifi.',
'DATN-smart-locker-main/backend/smart-locker-backend/src/main/java/com/ptit/smartlocker/service: MqttService, ShipperService, PickupService, AuthService, OrderService và LockerService.',
'Backend config: MqttConfig, SecurityConfig, LockerDataSeeder; entity/repository và application.properties; schema.sql.',
'Frontend: services/api.js, services/routingApi.js, utils/lockerHealth.js, LockerMap, LockerNetworkMapTab, ShipperRouteMap và các màn hình theo vai trò.']:doc.add_paragraph(s)

# Normalize source-specific layout conservatively. Use source paper dimensions/margins.
normal=doc.styles['Normal']
normal.font.name='Times New Roman';normal.font.size=Pt(13);normal.font.color.rgb=RGBColor(0,0,0)
normal.paragraph_format.line_spacing=1.3
normal.paragraph_format.space_after=Pt(6)
for s in doc.styles:
    if s.type==1 and ('heading' in s.name.lower() or s.name in ['Title','Subtitle']):
        s.font.name='Times New Roman';s.font.color.rgb=RGBColor(0,0,0)
        s.paragraph_format.keep_with_next=True
for p in allp():
    t=text(p)
    if not t.strip():continue
    if p.style.name.lower().startswith('toc'):continue
    # Map original numeric style IDs into actual outline levels so refreshed TOC works.
    sid=p.style.style_id
    if sid=='2' or t.startswith('CHƯƠNG ') or t in ['PHẦN MỞ ĐẦU','KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN','TÀI LIỆU THAM KHẢO']:
        p.style='Heading 1';p.paragraph_format.page_break_before=True
    elif re.match(r'^[123]\.\d+\.\d+\.\d+\.',t):p.style='Heading 4'
    elif re.match(r'^[123]\.\d+\.\d+\.',t):p.style='Heading 3'
    elif re.match(r'^[123]\.\d+\.',t):p.style='Heading 2'
    if p.style.name.startswith('Heading'):
        for run in p.runs:run.font.color.rgb=RGBColor(0,0,0)
    if t.startswith('Hình ') or t.startswith('Bảng '):
        p.paragraph_format.keep_with_next=False
        p.paragraph_format.keep_together=True

# Ask Word to update fields, but preserve original TOC/list field machinery.
setting=doc.settings.element.find(qn('w:updateFields'))
if setting is None:setting=OxmlElement('w:updateFields');doc.settings.element.append(setting)
setting.set(qn('w:val'),'true')
doc.core_properties.title='Bản đồ hệ thống tủ giao nhận đồ thông minh ứng dụng IoT'
doc.core_properties.subject='Bản tham khảo biên tập từ DeCuong_V4 và đối chiếu mã nguồn'
doc.core_properties.comments='Bản sao tham khảo; số liệu thử nghiệm chưa được tự tạo.'
doc.save(OUT)
assert hashlib.sha256(SRC.read_bytes()).hexdigest()==before_hash,'Original changed!'
(ROOT/'report_work/revision_log.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'output':str(OUT),'paragraph_revisions':len(changes),'original_sha256':before_hash,'tables':len(doc.tables),'images':len(doc.inline_shapes)},ensure_ascii=True))
