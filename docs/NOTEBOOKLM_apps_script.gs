/**
 * BTC_FORECAST -> NotebookLM: chép các tệp .md trong thư mục Drive sang Google Docs cùng tên.
 * NotebookLM tự cập nhật nguồn Google Docs, nên mỗi khi phần mềm ghi hồ sơ mới thì sổ của coin đó cũng mới theo.
 *
 * Cài 1 lần (đăng nhập đúng tài khoản dùng NotebookLM):
 *  1. Mở https://script.google.com -> Dự án mới, dán toàn bộ tệp này vào, bấm Lưu.
 *  2. Chọn hàm caiDat -> Chạy -> đọc quyền Google hỏi (Drive, Docs, hẹn giờ) rồi tự quyết định cho phép.
 *  3. Trong thư mục BTC_FORECAST_NotebookLM sẽ có Google Docs "HO_SO_ZEC"...; thêm Docs đó vào sổ NotebookLM.
 * Gỡ: chạy hàm goBo.
 *
 * Script chỉ đọc / ghi trong đúng thư mục bên dưới, không xóa tệp, không chia sẻ gì ra ngoài.
 */
const THU_MUC = 'BTC_FORECAST_NotebookLM';

function caiDat() {
  goBo();
  ScriptApp.newTrigger('dongBo').timeBased().everyMinutes(15).create();
  dongBo();
}

function goBo() {
  ScriptApp.getProjectTriggers().forEach(t => { if (t.getHandlerFunction() === 'dongBo') ScriptApp.deleteTrigger(t); });
}

function dongBo() {
  const khoa = LockService.getScriptLock();
  if (!khoa.tryLock(1000)) return;
  try {
    const goc = DriveApp.getRootFolder().getFoldersByName(THU_MUC);
    if (!goc.hasNext()) throw new Error('Chưa thấy thư mục ' + THU_MUC + ' trong Drive của tôi');
    const muc = goc.next(), nho = PropertiesService.getScriptProperties(), tep = muc.getFiles();
    while (tep.hasNext()) {
      const f = tep.next(), m = f.getName().match(/^(HO_SO_[A-Z0-9]+|CAU_HOI_NGHIEN_CUU|BANG_100_COIN|BAO_CAO_BTC|BAO_CAO_NGAY)\.md$/);
      if (!m) continue;
      const luc = String(f.getLastUpdated().getTime());
      if (nho.getProperty(m[1]) === luc) continue;
      ghiDocs(muc, m[1], f.getBlob().getDataAsString('UTF-8'));
      nho.setProperty(m[1], luc);
    }
  } finally {
    khoa.releaseLock();
  }
}

function ghiDocs(muc, ten, chu) {
  const co = muc.getFilesByName(ten);
  let id = null;
  while (co.hasNext()) {
    const f = co.next();
    if (f.getMimeType() === MimeType.GOOGLE_DOCS) { id = f.getId(); break; }
  }
  if (!id) {
    const moi = DocumentApp.create(ten);
    id = moi.getId();
    moi.saveAndClose();
    DriveApp.getFileById(id).moveTo(muc);
  }
  const doc = DocumentApp.openById(id), than = doc.getBody(), H = DocumentApp.ParagraphHeading;
  than.appendParagraph('');            // Docs luôn cần ít nhất 1 đoạn trước khi xóa nội dung cũ
  than.clear();
  chu.split('\n').forEach(d => {
    if (!d.trim()) return;
    const h = d.match(/^(#{1,3}) (.*)$/);
    if (h) than.appendParagraph(h[2]).setHeading([H.HEADING1, H.HEADING2, H.HEADING3][h[1].length - 1]);
    else than.appendParagraph(d.replace(/^- /, '• ')).setHeading(H.NORMAL);
  });
  doc.saveAndClose();
}
