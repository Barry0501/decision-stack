---
name: write-spec
description: "Dùng khi viết hoặc viết lại spec cho một feature (từ code hoặc yêu cầu) trong dự án có decision-stack (thư mục decision-stack/ hoặc file decision-stack.yml): ghi thành quyết định SPEC ở L4 theo template cố định, tra quyết định đang có trước, và kiểm kê checklist trước khi giao."
---

# Viết spec feature theo template

## Gắn với kho quyết định

Thư mục kho (gọi là `KHO`) là `decision-stack/` ở gốc dự án, hoặc chính gốc dự án nếu ở đó có `decision-stack.yml`. Không có cả hai thì dừng và gợi ý `/decision-stack:init`. Chỗ nào mục này khác Quy trình hay Template thì theo mục này.

### Trước khi viết

- Tra quyết định theo module và chủ đề (skill `query-decisions`), kể cả bản `draft` (`--status all`).
- Feature đã có SPEC thì sửa chính file đó và giữ mã cũ. Không tạo spec song song ở thư mục khác.
- Đọc mọi quyết định mà SPEC trỏ tới bằng `depends_on`, và các chuẩn dùng chung liên quan (tiền, truy vết, đồng thời, chống gửi trùng, múi giờ).
- Mã mới (RULE, AC) nối tiếp mã lớn nhất đang có. Không dùng lại mã đã mang nghĩa khác.

### Khi viết

- File đích: `KHO/decisions/L4-specs/<module>/SPEC-<MÃ>-<số>-<tên>.md`.
- Tên file bắt đầu bằng đúng `id`. Front matter theo `KHO/schemas/decision.schema.json`; khung tối thiểu:

```yaml
---
id: SPEC-ABC-001
title: "Tên feature"
layer: 4
status: draft
date: YYYY-MM-DD
owners: [người phụ trách]
scope: [ten-module]
depends_on: [STD-XXX-001]
rubric:
  harmful_if_violated: false
  machine_checkable: false
  cross_module_guidance: false
  shared_convention: false
  single_module_behavior: true
rules:
  - id: SPEC-ABC-001.R1
    subject: namespace.chu-the.thuoc-tinh
    modality: VALUE
    value: giá trị
---
```

- `depends_on` **bắt buộc có ít nhất một** quyết định ở L4 trở xuống. Kho chưa có quyết định nào phù hợp thì dừng, nói rõ, và đề xuất một chuẩn ở dạng `draft` để người dùng duyệt; không trỏ bừa cho đủ.
- Quyết định mới để `status: draft`. Người soạn không tự chuyển sang `accepted`, không tự điền `layer_confirmed_by`.
- `rules` chỉ ghi các quy tắc phát biểu được thành một chủ đề (`subject`) và một yêu cầu; nội dung phải khớp phần văn xuôi. Tra `KHO/generated/subjects.md` trước; chủ đề mới phải khai trong `subjects` của `KHO/subjects.yml` kèm `description`, và đoạn đầu của nó phải có trong `namespaces`.
- Feature thuộc module mới thì khai module trong `KHO/decision-stack.yml`.
- Điền `rubric`. Chạy `decisions_classify.py`; chủ đề nhạy cảm (tiền, xác thực, dữ liệu cá nhân) sẽ đòi người có quyền duyệt xác nhận layer: báo người dùng, không tự xác nhận.
- Quy tắc đã có ở `INV-`, `PRN-`, `STD-` thì không chép lại: ghi "Theo `<ID>`" và thêm vào `depends_on`. Mục 3.2 và 3.3 của template vẫn giữ, nội dung là tham chiếu.
- Nội dung mâu thuẫn với quyết định ở layer thấp hơn: dừng và hỏi người dùng chọn đổi spec, đổi chuẩn, hay xin ngoại lệ (`KHO/waivers/`, theo `waiver.schema.json`). Không tự coi code là đúng.

### Khi sửa SPEC đã accepted

- Không xoá mục hay nội dung đã duyệt nếu người dùng chưa yêu cầu. Muốn chuyển chỗ thì nói rõ trước.
- Sửa phần thân cũng làm sổ cái cũ đi: phải ghi sổ lại. Sổ chỉ ghi thêm, nên trình lý do và chờ người dùng đồng ý.
- Người dùng chốt "theo code" mà trái một chuẩn `STD-`: hỏi chọn xin ngoại lệ hay giữ chuẩn và coi là lỗi code.

### Không đưa vào quyết định

Kết quả nghiệm thu, sai lệch so với code, vị trí code (mục 5.2 và phụ lục A) ghi ở báo cáo riêng ngoài `KHO` (dự án có thư mục `acceptance/<module>/` thì đặt ở đó), trỏ về mã quy tắc; báo cáo không chép mật khẩu, khoá hay dữ liệu cá nhân. Trong SPEC, mục 5.2 chỉ ghi "Xem báo cáo" kèm đường dẫn, phụ lục A ghi "Không áp dụng".

### Trước khi báo xong

1. Đối chiếu từng quy tắc với mọi quyết định trong `depends_on` và cùng module, liệt kê chỗ nói khác nhau. Validator không bắt được mâu thuẫn trong văn xuôi.
2. Kiểm mã RULE và AC không trùng.
3. Chạy `python3 KHO/tools/decisions_validate.py`. Lỗi `LEDGER_*` thì xử lý ở bước sau.
4. Báo người dùng chạy `/decision-stack:save`, rồi `/decision-stack:review-decisions`.
5. Báo rõ chỗ mâu thuẫn còn lại. "Validate đạt" chỉ nói về hình thức.

## Quy trình

1. Xác định feature, nguồn (code, ticket, yêu cầu) và file đích. Nếu người dùng đưa template riêng thì template đó được ưu tiên; checklist vẫn áp dụng.
2. Đọc đủ nguồn: entity, migration, route, use case, repository, job nền, UI, điểm tích hợp, CI/CD.
3. Viết đúng 5 mục của template, đúng thứ tự, không bỏ mục.
4. Kiểm kê theo checklist, sửa chỗ thiếu, ghi bảng kết quả vào phụ lục.
5. Đối chiếu lại các khẳng định quan trọng với nguồn rồi mới báo xong.

## Nguyên tắc

- Ghi ở đầu file: ngày, nguồn (nhánh, commit), mô tả hiện trạng hay yêu cầu đã duyệt.
- Không bịa. Điều nguồn không cho biết (người chốt, thời gian lưu, khối lượng dự kiến) ghi **Chưa chốt** và đưa vào câu hỏi mở.
- Phân biệt: đã xác nhận từ code, suy đoán cần kiểm thử, chưa chốt.
- Mỗi quy tắc và tiêu chí có mã (vd. PRD-RULE-01, PRD-AC-01). Viết lại spec thì giữ mã cũ.
- Không dùng từ mơ hồ (nhanh, hợp lý, v.v.).
- Không ghi đè chỗ người dùng đã tự sửa (như tiêu đề).
- Ở cột đề xuất, câu trả lời hay ghi chú, không chỉ ghi mã (vd. "RULE-01"). Viết đủ nội dung quy tắc, mã để trong ngoặc phía sau.
- Người đọc là PM, QA và AI. Spec là spec nghiệp vụ, **không phải** thiết kế API: không ghi đường dẫn API, phương thức, mã HTTP hay mã lỗi kỹ thuật, trừ khi người dùng yêu cầu.
- Tiêu chí nghiệm thu viết bằng lời, có giá trị cụ thể, và nói kết quả quan sát được: người dùng thấy gì, dữ liệu có đổi hay không.

## Template

### 1. Mục đích, phạm vi và thuật ngữ
1.1 Vấn đề cần giải quyết và người dùng. 1.2 Trong phạm vi. 1.3 Thuật ngữ. Không viết mục "Ngoài phạm vi".

### 2. Nghiệp vụ
2.1 Ma trận vai trò × hành động và phạm vi dữ liệu. 2.2 Vòng đời trạng thái (ai chuyển, điều kiện). 2.3 Quy tắc và công thức, có ví dụ số. 2.4 Luồng chính và ngoại lệ. 2.5 Giao diện. 2.6 Khác biệt giữa đơn vị.

### 3. Dữ liệu và tích hợp
3.1 Mô hình dữ liệu (theo nghĩa nghiệp vụ). 3.2 Truy vết, xoá và lưu trữ, dữ liệu cũ, đồng thời. 3.3 Tích hợp: nguồn gốc dữ liệu, lỗi/thử lại/chống trùng, ảnh hưởng tới bên đang dùng.

### 4. Đường lỗi và phi chức năng
4.1 Lỗi và thông báo (tình huống, người dùng nhận được gì). 4.2 Tình huống: dữ liệu rỗng, nhập sai, thiếu quyền, mất mạng, bấm hai lần. 4.3 Hiệu năng theo khối lượng thật. 4.4 Bảo mật. 4.5 Triển khai, quay lui, sao lưu, giám sát. 4.6 Excel, báo cáo, in.

### 5. Nghiệm thu, khoảng trống và câu hỏi mở
5.1 Tiêu chí nghiệm thu (mã, cho trước/khi, thì, quy tắc liên quan), phủ mọi nhóm chức năng và đường lỗi. 5.2 Sai lệch và lỗi nghi ngờ (chỉ ghi đường dẫn tới báo cáo). 5.3 Câu hỏi mở và người quyết. 

### Phụ lục
A. File code (ghi "Không áp dụng"). B. Kết quả kiểm kê checklist.

## Checklist kiểm kê

Ghi mỗi mục: **Đạt**, **Chưa chốt** (thiếu quyết định, có câu hỏi ở 5.3), **Không áp dụng** (kèm lý do). Không đánh Đạt nếu chỉ nhắc tên mà không có nội dung.

- C01 Mục đích: vấn đề gì, cho ai
- C03 Bảng thuật ngữ
- C04 Ma trận vai trò × hành động
- C05 Phạm vi dữ liệu (của mình, phòng ban, chi nhánh, toàn công ty)
- C06 Vòng đời trạng thái
- C07 Quy tắc tính toán có ví dụ số, làm tròn, thuế, ngày hiệu lực
- C08 Ngoại lệ nghiệp vụ
- C09 Khác biệt giữa đơn vị (cấu hình hay cố định)
- C10 Truy vết: ai, lúc nào, trước và sau
- C11 Xoá, thời gian lưu, bản ghi đang được tham chiếu
- C12 Dữ liệu cũ và chuyển đổi
- C13 Đồng thời
- C14 Nguồn gốc dữ liệu tích hợp
- C15 Thử lại, chống gửi trùng, đối soát
- C16 Tương thích với bên đang dùng
- C17 Đường lỗi: rỗng, nhập sai, thiếu quyền, mất mạng, bấm hai lần
- C18 Hiệu năng theo khối lượng thật
- C19 Bảo mật và dữ liệu nhạy cảm
- C20 Triển khai, quay lui, sao lưu, giám sát
- C21 Excel, báo cáo, in
- C22 Mỗi yêu cầu có mã và kiểm thử được
- C23 Một cách hiểu, không mâu thuẫn
- C24 Câu hỏi mở có người quyết

Khi ít thời gian, làm kỹ trước: phân quyền, trạng thái, quy tắc tính toán, tích hợp.