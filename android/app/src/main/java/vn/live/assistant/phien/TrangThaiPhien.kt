package vn.live.assistant.phien

import vn.live.assistant.brain.CostStatus
import vn.live.assistant.brain.SendPhase
import vn.live.assistant.giong.DuongNghe
import vn.live.assistant.giong.Goi
import vn.live.assistant.giong.TrangThaiGoi
import vn.live.assistant.giong.TrangThaiNghe

// A3 UI (L-58, lead 23:29): trạng thái phiên chính, thuần Kotlin để test JVM. Màn hình chính, khung nổi và thông báo
// đều vẽ từ đây. Câu chữ ở CauPhien (docs/spec/android-ui-copy.md).

enum class Phien { CHUA_BAT_DAU, DANG_CHAY, DA_DUNG }

/** Suy ra, không đặt tay: "đang nghe" chỉ khi phiên chạy, có micro và PhienNghe (la-voice) báo đang nghe thật.
 *  NGHI_KHI_NOI: half_duplex, micro nghỉ trong lúc trợ lý chuẩn bị/đọc, không phải người dùng bấm tạm dừng. */
enum class Nghe { TAT, CHUA_SAN_SANG, DANG_NGHE, NGHI_KHI_NOI, TAM_DUNG }

enum class Luot { CHO, CHUAN_BI, NOI, NOI_CHEN }

/** Phạm vi chia sẻ chỉ đổi theo sự kiện thật. Bản này chưa đọc được metadata một app/toàn màn hình nên đang chia sẻ là
 *  CHUA_XAC_NHAN (android-ui-copy mục 5: không dựng bộ phát hiện giả). MOT_APP/TOAN_MAN_HINH để dành khi có nguồn tin. */
enum class ChiaSe { CHUA, CHUA_XAC_NHAN, MOT_APP, TOAN_MAN_HINH, NGUOI_DUNG_HUY, DA_DUNG }

data class TrangThaiPhien(
    val phien: Phien = Phien.CHUA_BAT_DAU,
    val coMic: Boolean = false,
    val goi: Goi = Goi(TrangThaiGoi.CHUA_KIEM),
    val nguoiDungTamNghe: Boolean = false,
    /** Trạng thái thật của PhienNghe; LOI kèm loiNghe (mã lỗi nhận dạng). */
    val ngheThat: TrangThaiNghe = TrangThaiNghe.DUNG,
    val loiNghe: String? = null,
    /** Giọng đọc trong máy: null đang khởi tạo, false không có giọng vi offline dùng được. */
    val giong: Boolean? = null,
    val luot: Luot = Luot.CHO,
    val soLuot: Int = 0,
    val chiaSe: ChiaSe = ChiaSe.CHUA,
    val khungNoi: Boolean = false,
    val coQuyenKhungNoi: Boolean = false,
    val coThongBao: Boolean = true,
    /** Nói chen chỉ khi đã xác nhận trên đúng thiết bị (android-ui-copy mục 6); A06 chưa đo nên mặc định false. */
    val noiChenDuoc: Boolean = false,
    val cauHoiCuoi: String? = null,
    /** Chữ bộ nhận dạng đang nghe được cho lượt chưa chốt (đoạn đã xong + kết quả tạm), CHỈ để hiện trên màn (lead 21:25):
     *  không ghi nhật ký, không gửi đi. Xoá khi lượt chốt, khi nghe dừng/tạm dừng/lỗi, khi Dừng phiên. */
    val chuDangNghe: String? = null,
    val traLoiCuoi: String? = null,
    /** Lỗi của giọng đọc trong máy (mã MayDoc). Khác loiTraLoi. */
    val loiDoc: String? = null,
    /** Lỗi của dịch vụ trả lời (mã client brain / StartRejected), câu ở CauLoiTraLoi. */
    val loiTraLoi: String? = null,
    /** Tiền của yêu cầu lượt hiện tại, theo settlement của client brain (đến sau delivery). */
    val tienYeuCau: TienYeuCau? = null,
    val tienChuaRo: Boolean = false,
    /** Đã Dừng phiên nhưng client còn đọc nốt usage (shutdown chưa xong): chưa được báo "Đã dừng". */
    val donDep: Boolean = false,
    /** Key dịch vụ trả lời đã lưu (Keystore) và nhãn phiên bản; không bao giờ mang key. */
    val coKey: Boolean = false,
    val nhanKey: String? = null,
    /** L-61: app có chế độ nhận giọng qua cáp (ChonDuongNghe). Đường thật đang dùng do ChonDuongNghe báo (baoDuong);
     *  null khi chưa nghe hoặc đang kiểm cáp. lyDoDuong: lý do về MAY (khong_co_token, tu_choi, het_han, …). */
    val coCheDoCap: Boolean = false,
    val duongNghe: DuongNghe? = null,
    val lyDoDuong: String? = null,
) {
    val nghe: Nghe get() = when {
        phien != Phien.DANG_CHAY -> Nghe.TAT
        !coMic -> Nghe.CHUA_SAN_SANG
        nguoiDungTamNghe -> Nghe.TAM_DUNG
        ngheThat == TrangThaiNghe.NGHE -> Nghe.DANG_NGHE
        ngheThat == TrangThaiNghe.TAM_NGHI_KHI_DOC -> Nghe.NGHI_KHI_NOI
        else -> Nghe.CHUA_SAN_SANG
    }
    /** Gói đủ để bật nghe: đã cài (chưa thử thì câu thử đầu tiên xác nhận) hoặc đã sẵn sàng. */
    val goiChoNghe: Boolean get() = goi.trangThai == TrangThaiGoi.DA_CO_GOI_CHUA_THU || goi.trangThai == TrangThaiGoi.SAN_SANG
    /** Mọi phần đã dừng: nghe, nhìn, phát (mục 6.1: "Đã dừng" chỉ khi đủ). */
    val daDungHet: Boolean get() = !dangChiaSe && luot == Luot.CHO && !donDep &&
        (ngheThat == TrangThaiNghe.DUNG || ngheThat == TrangThaiNghe.LOI)
    val dangChiaSe: Boolean get() = chiaSe == ChiaSe.CHUA_XAC_NHAN || chiaSe == ChiaSe.MOT_APP || chiaSe == ChiaSe.TOAN_MAN_HINH
    /** "Đang xem" chỉ khi phiên chạy và có nguồn thật; khung nổi không phải bằng chứng đã chia sẻ. */
    val dangXem: Boolean get() = phien == Phien.DANG_CHAY && dangChiaSe
    val dangTraLoi: Boolean get() = luot == Luot.CHUAN_BI || luot == Luot.NOI
}

data class TienYeuCau(val phase: SendPhase, val status: CostStatus?, val vnd: String?)

sealed class SuKien {
    object BatDau : SuKien()
    /** Kết thúc nghe/phát; DieuPhien gọi dừng chia sẻ, nguồn hình chỉ thành DA_DUNG khi service báo ChiaSeDung. */
    object DungPhien : SuKien()
    object TamNghe : SuKien()
    object TiepNghe : SuKien()
    data class QuyenMic(val co: Boolean) : SuKien()
    data class GoiDoi(val goi: Goi) : SuKien()
    data class NgheDoi(val t: TrangThaiNghe, val ma: String? = null) : SuKien()
    data class GiongDoc(val co: Boolean) : SuKien()
    /** Câu hỏi đã chốt: lượt của PhienNghe hoặc câu mẫu của nút thử. Chặn khi chưa có giọng đọc trong máy. */
    /** [mau]: câu của nút thử, trả lời bằng TraLoiMau thay vì dịch vụ trả lời. */
    data class CauHoi(val chu: String, val mau: Boolean = false) : SuKien()
    data class ChuDangNghe(val chu: String?) : SuKien()
    object CoAmTraLoi : SuKien()             // âm đầu tiên của câu trả lời đã phát (MayDoc báo CoAm)
    data class TraLoiXong(val chu: String) : SuKien()
    data class TraLoiLoi(val ma: String) : SuKien()
    /** Dịch vụ trả lời lỗi; [chuDaNhan] giữ lại với dấu chưa hoàn chỉnh (6.2), không đọc lại. */
    data class LoiTraLoi(val ma: String, val chuDaNhan: String = "") : SuKien()
    data class TienLuot(val luot: Int, val tien: TienYeuCau) : SuKien()
    object TienChuaRo : SuKien()
    data class DonDep(val dang: Boolean) : SuKien()
    data class KeyDoi(val co: Boolean, val nhan: String?) : SuKien()
    object CheDoCap : SuKien()
    data class DuongDoi(val duong: DuongNghe, val lyDo: String?) : SuKien()
    object HuyTraLoi : SuKien()
    object NguoiDungNoiChen : SuKien()
    object ChiaSeBatDau : SuKien()           // service chụp đã chạy sau khi người dùng đồng ý trong hộp Android
    object ChiaSeHuy : SuKien()              // người dùng hủy hộp chia sẻ
    object ChiaSeDung : SuKien()             // service chụp đã dừng (người dùng, Dừng phiên hoặc Android)
    data class KhungNoi(val bat: Boolean) : SuKien()
    data class QuyenKhungNoi(val co: Boolean) : SuKien()
    data class QuyenThongBao(val co: Boolean) : SuKien()
}

fun TrangThaiPhien.ap(e: SuKien): TrangThaiPhien = when (e) {
    SuKien.BatDau -> if (phien == Phien.DANG_CHAY) this
        else copy(phien = Phien.DANG_CHAY, nguoiDungTamNghe = false, luot = Luot.CHO, loiDoc = null, loiTraLoi = null,
            tienChuaRo = false)
    SuKien.DungPhien -> if (phien != Phien.DANG_CHAY) this
        else copy(phien = Phien.DA_DUNG, luot = Luot.CHO, nguoiDungTamNghe = false, duongNghe = null, lyDoDuong = null,
            chuDangNghe = null)
    SuKien.TamNghe -> if (nghe == Nghe.DANG_NGHE || nghe == Nghe.NGHI_KHI_NOI) copy(nguoiDungTamNghe = true) else this
    SuKien.TiepNghe -> copy(nguoiDungTamNghe = false)
    is SuKien.QuyenMic -> copy(coMic = e.co)
    is SuKien.GoiDoi -> copy(goi = e.goi)
    is SuKien.NgheDoi -> copy(ngheThat = e.t, loiNghe = if (e.t == TrangThaiNghe.LOI) e.ma else null,
        chuDangNghe = if (e.t == TrangThaiNghe.NGHE || e.t == TrangThaiNghe.TAM_NGHI_KHI_DOC) chuDangNghe else null)
    is SuKien.ChuDangNghe -> copy(chuDangNghe = e.chu?.trim()?.takeIf { it.isNotEmpty() && phien == Phien.DANG_CHAY })
    is SuKien.GiongDoc -> copy(giong = e.co)
    is SuKien.CauHoi -> if (phien != Phien.DANG_CHAY || dangTraLoi || giong != true || e.chu.isBlank()) this
        else copy(luot = Luot.CHUAN_BI, soLuot = soLuot + 1, cauHoiCuoi = e.chu.trim(), chuDangNghe = null, traLoiCuoi = null, loiDoc = null,
            loiTraLoi = null, tienYeuCau = null)
    SuKien.CoAmTraLoi -> if (luot == Luot.CHUAN_BI) copy(luot = Luot.NOI) else this
    is SuKien.TraLoiXong -> if (dangTraLoi) copy(luot = Luot.CHO, traLoiCuoi = e.chu) else this
    is SuKien.TraLoiLoi -> if (dangTraLoi) copy(luot = Luot.CHO, loiDoc = e.ma) else this
    is SuKien.LoiTraLoi -> if (dangTraLoi) copy(luot = Luot.CHO, loiTraLoi = e.ma,
        traLoiCuoi = e.chuDaNhan.trim().takeIf { it.isNotEmpty() }?.let { "$it…" }) else this
    is SuKien.TienLuot -> if (e.luot == soLuot) copy(tienYeuCau = e.tien) else this
    SuKien.TienChuaRo -> copy(tienChuaRo = true)
    is SuKien.DonDep -> copy(donDep = e.dang)
    is SuKien.KeyDoi -> copy(coKey = e.co, nhanKey = if (e.co) e.nhan else null)
    SuKien.CheDoCap -> copy(coCheDoCap = true)
    is SuKien.DuongDoi -> if (phien == Phien.DANG_CHAY) copy(duongNghe = e.duong, lyDoDuong = e.lyDo) else this
    SuKien.HuyTraLoi -> if (dangTraLoi || luot == Luot.NOI_CHEN) copy(luot = Luot.CHO) else this
    SuKien.NguoiDungNoiChen -> if (noiChenDuoc && luot == Luot.NOI) copy(luot = Luot.NOI_CHEN) else this
    SuKien.ChiaSeBatDau -> copy(chiaSe = ChiaSe.CHUA_XAC_NHAN)
    SuKien.ChiaSeHuy -> if (dangChiaSe) this else copy(chiaSe = ChiaSe.NGUOI_DUNG_HUY)
    SuKien.ChiaSeDung -> if (dangChiaSe) copy(chiaSe = ChiaSe.DA_DUNG) else this
    is SuKien.KhungNoi -> copy(khungNoi = e.bat && coQuyenKhungNoi)
    is SuKien.QuyenKhungNoi -> copy(coQuyenKhungNoi = e.co, khungNoi = khungNoi && e.co)
    is SuKien.QuyenThongBao -> copy(coThongBao = e.co)
}
