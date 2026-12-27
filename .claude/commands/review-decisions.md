---
description: Soát các quyết định thay đổi trên nhánh hiện tại (layer, mâu thuẫn trong văn xuôi, subject trùng nghĩa)
argument-hint: "[all | ID ...] [--comment]"
---

Soát lại các quyết định trong kho này ở những chỗ mà công cụ tự động không bắt được, rồi báo cáo cho người duyệt.

Tham số người dùng đưa: $ARGUMENTS

## Vị trí kho

Nếu gốc dự án có thư mục `decision-stack/` chứa `decisions/`, đó là kho quyết định: mọi đường dẫn và lệnh bên dưới tính từ thư mục đó (chạy `cd decision-stack` trước, và thêm `--relative` vào `git diff`). Nếu không, kho nằm ở gốc dự án. README.md được nhắc bên dưới là README của framework, có thể không có trong dự án.

## Bối cảnh

Kho này là kho quyết định 5 layer, layer thấp thắng khi xung đột. README.md của framework mô tả mô hình. Các công cụ trong `tools/` đã kiểm tra được mọi thứ có cấu trúc: schema, `depends_on`, waiver, xung đột giữa hai rule cùng `subject`, subject ngoài danh mục. Việc của bạn là phần còn lại, tức những chỗ cần đọc hiểu:

1. **Layer có đúng không.** Công cụ chỉ đối chiếu layer khai báo với rubric do chính người viết điền. Nếu người viết trả lời rubric sai thì máy tin theo.
2. **Mâu thuẫn nằm trong văn xuôi.** Hai quyết định nói ngược nhau ở phần mô tả mà không có rule có cấu trúc nào thể hiện điều đó, hoặc phần mô tả của một quyết định nói khác với chính rule của nó.
3. **Subject trùng nghĩa.** Một subject mới trong `subjects.yml` nói về cùng một thứ với subject đã có nhưng dưới tên khác hẳn, khiến hai rule lẽ ra xung đột lại không bao giờ được so với nhau. Tương tự, một rule dùng subject có sẵn nhưng thực ra nói về thứ khác.

Kết quả của bạn là ý kiến tham khảo cho người duyệt, không phải cổng chặn merge. Vì vậy một phát hiện sai vẫn tốn thời gian của họ: chỉ nêu điều bạn chỉ ra được bằng trích dẫn cụ thể từ file.

## Phạm vi

- Không có tham số: các quyết định và phần `subjects.yml` thay đổi trên nhánh hiện tại so với `origin/main` (`git diff --name-status origin/main...HEAD`, cộng với thay đổi chưa commit). Nếu không có gì thay đổi, nói vậy và hỏi người dùng có muốn soát toàn bộ không.
- `all`: mọi quyết định đang `draft` hoặc `accepted`.
- Một hay nhiều ID (ví dụ `SPEC-PRD-001`): chỉ các quyết định đó.

Dù phạm vi nào, để tìm mâu thuẫn bạn vẫn phải đọc các quyết định khác có liên quan: những quyết định mà nó `depends_on`, và những quyết định cùng scope hoặc cùng namespace subject. `generated/effective-rules/<module>.md` và `generated/subjects.md` giúp tìm nhanh.

## Cách làm

Trước hết chạy hai lệnh sau để lấy phần máy đã kiểm tra, và đừng lặp lại những gì chúng đã báo:

```bash
python tools/decisions_validate.py
python tools/decisions_classify.py --all
```

Với từng quyết định trong phạm vi:

- Đọc tiêu đề, phần thân và các rule, rồi tự xác định layer trước khi so với layer khai báo. Hỏi lần lượt, dừng ở câu đầu tiên trả lời "có": (1) vi phạm thì hỏng dữ liệu, mất tiền, lộ bảo mật hoặc phạm pháp bất kể ngữ cảnh, và kiểm chứng được bằng máy; (2) là định hướng cho mọi module, có nhiều cách hiện thực hợp lệ; (3) là cách làm cụ thể dùng chung cho từ 2 module trở lên; (4) chỉ nói về hành vi nghiệp vụ của một module; (5) chỉ ảnh hưởng một màn hình, một ticket hay một cấu hình. Phân loại theo thuộc tính của quyết định, không theo chủ đề: "bảo mật" có thể nằm ở cả 5 layer.
- Hai kiểu xếp sai có hậu quả khác nhau, nên nêu rõ kiểu nào: xếp một quyết định thường vào L1 làm hệ thống cứng lại vì L1 không có waiver; xếp một invariant lên layer cao khiến nó bị layer khác ghi đè.
- So đáp án `rubric` trong front matter với nội dung thật. Nếu một đáp án không khớp nội dung, chỉ ra đáp án nào.
- Kiểm tra phần thân có nói điều gì mà rule không thể hiện, hoặc ngược với rule, hoặc ngược với một quyết định ở layer thấp hơn.
- Với mỗi subject mà quyết định dùng, đọc mô tả của nó trong `subjects.yml` và xác nhận rule thật sự nói về thứ đó.

Với `subjects.yml`, so từng subject mới hoặc bị sửa với các subject sẵn có trong cùng namespace và ở namespace gần nghĩa.

Bạn không sửa quyết định, không sửa `subjects.yml`, không thêm `layer_confirmed_by`. Việc xác nhận layer thuộc về người có quyền duyệt.

## Báo cáo

Viết bằng tiếng Việt. Mở đầu bằng một câu kết luận: có bao nhiêu phát hiện, cái nào đáng xem nhất, hoặc không có gì.

Sau đó là một bảng, mỗi quyết định trong phạm vi một dòng: ID, layer khai báo, layer bạn đánh giá, khớp hay lệch.

Rồi liệt kê phát hiện, cái nghiêm trọng nhất trước. Mỗi phát hiện gồm: file và quyết định liên quan, trích nguyên văn chỗ có vấn đề, vì sao đó là vấn đề, và một hướng xử lý cụ thể. Ghi rõ mức độ chắc chắn khi bạn không chắc. Nếu một nhóm (layer, văn xuôi, subject) không có phát hiện nào thì nói vậy trong một dòng, đừng độn thêm nhận xét cho đủ.

Kết thúc bằng những gì bạn chưa soát được và lý do, nếu có.

## Đăng lên PR

Chỉ khi tham số có `--comment`: sau khi in báo cáo, đăng nó thành một comment lên PR của nhánh hiện tại bằng `gh pr comment --body-file <file>`. Mở đầu comment bằng một dòng nói rõ đây là nhận xét tham khảo do Claude soát, không phải kết quả CI. Nếu nhánh chưa có PR, nói vậy và không đăng. Không có `--comment` thì không đăng gì lên GitHub.
