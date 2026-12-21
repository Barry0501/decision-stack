// Fixture: test giao diện gắn annotation @rule.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DeleteProjectDialog } from "./delete-project-dialog";

// @rule STD-UI-003.R1
test("nút xóa chỉ bật sau khi nhập đúng tên dự án", async () => {
  render(<DeleteProjectDialog projectName="alpha" />);
  const confirm = screen.getByRole("button", { name: "Xóa dự án" });
  expect(confirm).toBeDisabled();
  await userEvent.type(screen.getByLabelText("Nhập tên dự án để xác nhận"), "alpha");
  expect(confirm).toBeEnabled();
});

// @rule STD-UI-003.R2
test("hộp thoại nêu rõ thứ sẽ mất", () => {
  render(<DeleteProjectDialog projectName="alpha" reportCount={5} />);
  expect(screen.getByText("Bạn sẽ mất 5 báo cáo của dự án alpha.")).toBeVisible();
});
