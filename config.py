from pathlib import Path
import random

# ==========================================
# 1. QUAN LY DUONG DAN (PATH CONFIGURATION)
# ==========================================
BASE_DIR = Path(__file__).resolve().parent

DB_PATH = str(BASE_DIR / "koc_leads.db")
ACTIVE_PROJECT = "ciloa"  # Dự án hiện tại đang kích hoạt ('ciloa' hoặc 'bot_giat')
SERVICE_ACCOUNT_PATH = str(BASE_DIR / "service_account.json")
ZALO_PROFILE_PATH = str(BASE_DIR / "zalo_profile")
TIKTOK_PROFILE_PATH = str(BASE_DIR / "tiktok_profile")
TIKTOK_INBOX_PROFILE_PATH = str(BASE_DIR / "tiktok_inbox_profile")
TIKTOK_SESSION_PATH = str(BASE_DIR / "tiktok_session.json")
ZALO_SESSION_PATH = str(BASE_DIR / "zalo_session.json")


# ==========================================
# 2. CAU HINH GMAIL
# ==========================================
GMAIL_USER = 'anhquannnnn.98@gmail.com'
GMAIL_APP_PASSWORD = 'uonz yjhx cywh abuq'  # Password ứng dụng của bạn

# ==========================================
# 3. KICH BAN TIN NHAN
# ==========================================

# --- DANH SACH 10 KICH BAN INTRO (DOAN DAU) ---
# Cac kịch bản này sẽ được chọn ngẫu nhiên để tránh spam
MESSAGE_INTROS = [
    "Mình tên là Quân, đến từ đội ngũ của CILOA Watch - thương hiệu đồng hồ đã có mặt tại 6 quốc gia, riêng tại thị trường Việt Nam đã bán được hơn 300 nghìn sản phầm. Hiện tại, bên mình đang có nhu cầu hợp tác với bạn theo hình thức booking KOC để livestream hoặc video review sản phẩm, và tụi mình nhận thấy nội dung của bạn rất phù hợp với định hướng thương hiệu của CILOA Watch.",
    
    "Mình là Quân Trần, đại diện CILOA Watch. Tụi mình là brand đồng hồ quốc tế đã phủ sóng 6 quốc gia và đạt mốc 300.000 sản phẩm bán ra tại VN. CILOA đang tìm kiếm KOC để hợp tác booking Review/Livestream, và nhận thấy phong cách của bạn cực kỳ tương đồng với giá trị mà thương hiệu đang hướng tới.",
    
    "Chào bạn, mình là Quân. CILOA Watch (brand đã bán 300k+ sản phẩm tại VN và có mặt ở 6 nước) đang có kế hoạch booking KOC cho dòng sản phẩm mới. Xem qua kênh của bạn, tụi mình thấy rất ấn tượng và muốn mời bạn hợp tác Review hoặc Livestream vì nội dung của bạn rất đúng định hướng của brand.",
    
    "Mình tên là Quân từ team CILOA Watch. Bên mình là thương hiệu đồng hồ có mặt tại 6 nước, riêng Việt Nam đã có hơn 300 nghìn khách hàng tin dùng. CILOA muốn mời bạn hợp tác theo hình thức booking KOC livestream/video review vì tụi mình thấy nội dung bạn làm rất chất lượng và hợp với định hướng thương hiệu.",
    
    "Quân từ CILOA Watch chào bạn nhé! Bên mình là thương hiệu đồng hồ quốc tế (6 quốc gia) với hơn 300k sản phẩm đã bán tại VN. Hiện CILOA đang muốn booking KOC để làm video review hoặc livestream, và thấy kênh của bạn có phong cách rất phù hợp với sản phẩm bên mình.",
    
    "Chào bạn, mình là Quân. Đại diện cho CILOA Watch - thương hiệu đồng hồ đã bán được hơn 300 nghìn sản phẩm tại VN và hiện diện ở 6 quốc gia. Tụi mình đang có nhu cầu booking KOC Review/Livestream và nhận thấy nội dung của bạn rất tiềm năng, đúng với tiêu chí và định hướng mà CILOA đang tìm kiếm.",
    
    "Mình là Quân Trần đến từ CILOA Watch. Với vị thế là brand đã có mặt tại 6 nước và bán hơn 300k sản phẩm tại Việt Nam, CILOA rất mong muốn mời bạn hợp tác booking Video Review hoặc Livestream. Tụi mình đánh giá cao nội dung trên kênh của bạn và thấy rất hợp với phong cách thương hiệu.",
    
    "Chào bạn, Quân từ đội ngũ CILOA Watch đây ạ. Bên mình là brand quốc tế (6 quốc gia) và đã trao tay hơn 300 nghìn sản phẩm tới khách hàng Việt. Hiện tại CILOA đang tìm KOC hợp tác booking livestream/review, và thấy nội dung của bạn rất phù hợp để lan tỏa hình ảnh thương hiệu bên mình.",
    
    "Mình là Quân, từ team CILOA Watch. Bên mình hiện có mặt tại 6 quốc gia và đã bán 300k+ sản phẩm tại VN. CILOA đang có nhu cầu booking KOC Review/Livestream và nhận thấy nội dung của bạn rất 'match' với định hướng thương hiệu của tụi mình.",
    
    "Chào bạn, mình tên là Quân, đại diện CILOA Watch. Tụi mình là thương hiệu đồng hồ đã bán hơn 300 nghìn sản phẩm tại VN và có mặt ở 6 nước. CILOA đang tìm KOC hợp tác booking livestream/review, và nhận thấy nội dung của bạn rất phù hợp với định hướng thương hiệu của bên mình."
]

# --- PHAN THAN TIN NHAN CO DINH ---
MESSAGE_BODY = """Bạn vui lòng xem qua chi tiết sản phẩm tại link đính kèm bên dưới.

Thông tin về shop:
• Link SHOP tham khảo: https://vt.tiktok.com/ZS9tQ8GJe/?page=TikTokShop
• Link SẢN PHẨM cần liên kết: https://vt.tiktok.com/ZS9tQ4F25/?page=TikTokShop
 
Với mẫu nữ thì bên mình muốn đẩy các mẫu sau:

https://vt.tiktok.com/ZS9F5gu1Ch8kE-GhJdY/ (HOT)
https://vt.tiktok.com/ZS9F5gxfmfbKa-6nG3s/
https://vt.tiktok.com/ZS9YrrmujASen-Y6IJf/ (HOT)

Tụi mình rất mong sớm nhận được phản hồi từ bạn và trao đổi thêm về hình thức hợp tác
Cảm ơn bạn rất nhiều!

Trân trọng,
Quân Trần
CILOA Watch Team"""

SHEET_ID = '1tYwXDpv3rOuYMlZVKYBnyS2QeY3e6aK9KL3c6D0pfN8'
TAB_NAME = 'CHƯA GỬI YC'
TAB_NAME_BOT_GIAT = 'CHƯA GỬI YC - HBT'  # Tên Tab trên Google Sheet cho dự án Bột giặt HARBJOEN
ADMIN_EMAIL = GMAIL_USER

# --- HAM TAO TIN NHAN NGAU NHIEN ---
def get_random_message(name):
    if ACTIVE_PROJECT == "bot_giat":
        return get_random_message_bot_giat(name)
    else:
        intro = random.choice(MESSAGE_INTROS)
        return f"Chào {name},\n\n{intro}\n\n{MESSAGE_BODY}"

# ==========================================
# 4. KICH BAN NHAC NHO (REMINDER MESSAGES)
# ==========================================
REMINDER_MESSAGES = [
    # Lan 1
    """Hello {name}, đối với chiến dịch lần này, CILOA đã chọn lọc ra những mẫu bán chạy cực kỳ phù hợp với phong cách của bạn. 

Bạn xem qua và gửi yêu cầu nhận mẫu trực tiếp qua link TikTok Shop dưới đây giúp mình nhé:

Mẫu nữ:
https://vt.tiktok.com/ZS9YrrmujASen-Y6IJf/ (HOT)
https://vt.tiktok.com/ZS9F5gu1Ch8kE-GhJdY/
https://vt.tiktok.com/ZS9F5gxfmfbKa-6nG3s/

Mẫu nam tùy chọn: 
https://vt.tiktok.com/ZS9tQ4F25/?page=TikTokShop

Thao tác nhận mẫu rất đơn giản: bạn chỉ cần truy cập vào link sản phẩm và nhấn nút 'Yêu cầu mẫu' trực tiếp trên giao diện TikTok Shop.

Sau khi hoàn tất, nhờ bạn chụp lại màn hình mẫu sản phẩm đã chọn gửi giúp mình nhé. Việc này giúp mình chủ động đối soát và báo bộ phận kho ưu tiên đóng hàng gửi đến bạn nhanh nhất có thể""",
    
    # Lan 2
    "Không biết bạn đã nhận được tin nhắn sáng nay của mình chưa ạ? Bạn hỗ trợ gửi yêu cầu nhận mẫu sớm để bên mình giữ slot mẫu cho bạn nhé. Lúc nào bạn thao tác thành công hãy báo mình ngay để mình gửi thông tin cho kho chuyển hàng sớm nhất có thể nhé. Cảm ơn bạn nhiều",
    
    # Lan 3
    "Chào {name}, mình nhắc lại một chút về hàng mẫu CILOA. Hiện tại kho đang bắt đầu đóng hàng cho đợt chiến dịch này rồi, bạn gửi yêu cầu ngay để không bị trễ lịch lên clip nhé",
    
    # Lan 4
    "Bạn ơi, mình vẫn chưa thấy yêu cầu mẫu từ bạn. Không biết bạn có gặp khó khăn gì trong lúc thao tác gửi yêu cầu không nhỉ?",
    
    # Lan 5
    "{name} hỗ trợ gửi yêu cầu mẫu trong sáng nay giúp mình nhé. Đây là đợt hàng mẫu cuối cùng của tuần này rồi, nếu trễ thì phải đợi sang tuần sau bên mình mới gửi hàng được đó. Cần hỗ trợ nhắn mình nhé!",
    
    # Lan 6
    "Chào bạn, đây là tin nhắn nhắc nhở cuối cùng về việc gửi yêu cầu mẫu cho chiến dịch lần này. Nếu hết hôm nay hệ thống vẫn chưa nhận được yêu cầu, bên mình xin phép sẽ tạm dừng hợp tác để dành slot cho các bạn khác. Rất mong nhận được phản hồi từ bạn!"
]

# ==========================================
# 5. CAU HINH TIN NHAN DU AN BOT GIAT HARBJOEN
# ==========================================

# --- DANH SACH 10 KICH BAN INTRO CHO HARBJOEN ---
MESSAGE_INTROS_BOT_GIAT = [
    "Mình tên là Quân, đến từ đội ngũ của HARBJOEN - thương hiệu nước giặt sinh học cao cấp, giặt xả 2 trong 1 cực kỳ an toàn cho da và lưu hương lâu. Hiện tại, bên mình đang có nhu cầu hợp tác với bạn theo hình thức booking KOC làm video review/livestream giới thiệu sản phẩm mới, và thấy nội dung của bạn rất thích hợp với định hướng của HARBJOEN.",
    
    "Mình là Quân Trần, đại diện nhãn hàng nước giặt sinh học HARBJOEN. Bên mình đang tìm kiếm KOC hợp tác Review/Livestream cho dòng nước giặt xả thế hệ mới bảo vệ sợi vải và an toàn sức khỏe. Kênh của bạn có phong cách rất phù hợp với tiêu chí mà thương hiệu HARBJOEN đang hướng tới.",
    
    "Chào bạn, mình là Quân từ team HARBJOEN. Nhãn hàng nước giặt sinh học HARBJOEN bên mình đang có kế hoạch booking KOC cho đợt chiến dịch lớn này. Xem qua nội dung trên kênh của bạn, tụi mình thấy rất ấn tượng và muốn mời bạn hợp tác trải nghiệm sản phẩm và lên clip review.",
    
    "Quân từ đội ngũ nước giặt HARBJOEN chào bạn nhé! Bên mình là thương hiệu chuyên về dòng sản phẩm giặt xả sinh học lành tính, an toàn tuyệt đối. Hiện HARBJOEN muốn booking KOC làm video review hoặc livestream vì thấy phong cách của bạn vô cùng phù hợp với sản phẩm bên mình.",
    
    "Chào bạn, mình là Quân đại diện HARBJOEN. Bên mình đang chuẩn bị ra mắt dòng nước giặt hương hoa thiên nhiên mới và rất mong muốn mời bạn hợp tác Review/Livestream. Tụi mình đánh giá rất cao chất lượng video của bạn và thấy rất hợp với tệp khách hàng của HARBJOEN.",
    
    "Mình là Quân Trần đến từ nhãn nước giặt HARBJOEN. Với dòng nước giặt xả sinh học thế hệ mới đang cực kỳ hot, bên mình rất mong muốn được gửi tặng mẫu thử miễn phí và hợp tác booking làm video với bạn. Rất mong nhận được phản hồi từ bạn nha.",
    
    "Chào bạn, Quân từ team HARBJOEN đây ạ. Bên mình chuyên cung cấp dòng nước giặt xả sinh học đậm đặc lưu hương. Hiện tại HARBJOEN đang triển khai chiến dịch booking KOC video review/livestream và nhận thấy kênh của bạn có lượng tương tác rất tốt, cực kỳ phù hợp với brand.",
    
    "Mình là Quân từ đội ngũ HARBJOEN. Thương hiệu nước giặt sinh học bên mình đang tìm KOC hợp tác video review và livestream đợt này. Nhận thấy nội dung kênh của bạn rất chất lượng, tụi mình muốn gửi sản phẩm mẫu full-size tặng bạn trải nghiệm thử và cùng hợp tác nhé.",
    
    "Chào bạn, mình tên là Quân, đại diện HARBJOEN. Nhãn hàng nước giặt sinh học HARBJOEN bên mình đang có chiến dịch booking KOC làm video review giới thiệu tính năng tẩy sạch vết bẩn cứng đầu cực tốt. Rất mong được kết nối hợp tác cùng bạn.",
    
    "Quân từ thương hiệu nước giặt HARBJOEN chào bạn! Bên mình có dòng nước giặt sinh học đậm đặc thơm lâu muốn gửi mẫu thử cho bạn review. Nội dung kênh của bạn rất phù hợp để cùng lan tỏa hình ảnh sản phẩm HARBJOEN đến mọi người."
]

# --- PHAN THAN TIN NHAN CO DINH CHO HARBJOEN ---
MESSAGE_BODY_BOT_GIAT = """Bạn vui lòng tham khảo chi tiết sản phẩm tại link dưới đây nhé:

Thông tin về shop:
• Link giới thiệu sản phẩm: https://drive.google.com/file/d/1wxDpnp-zxI23Lu1dEthOB-ZD4iczyLBo/view?usp=sharing

Với chiến dịch này, bên mình sẽ gửi sản phẩm mẫu full-size để bạn trải nghiệm thực tế và làm video.

Tụi mình rất mong sớm nhận được phản hồi hợp tác từ bạn. Cảm ơn bạn rất nhiều!

Trân trọng,
Quân Trần
HARBJOEN Team"""

# --- HAM TAO TIN NHAN HARBJOEN NGAU NHIEN ---
def get_random_message_bot_giat(name):
    intro = random.choice(MESSAGE_INTROS_BOT_GIAT)
    return f"Chào {name},\n\n{intro}\n\n{MESSAGE_BODY_BOT_GIAT}"

# --- KICH BAN NHAC NHO HARBJOEN (6 REMINDERS) ---
REMINDER_MESSAGES_BOT_GIAT = [
    # Lan 1
    """Hello {name}, đối với chiến dịch lần này, HARBJOEN đã chọn lọc dòng sản phẩm nước giặt xả sinh học thế hệ mới cực kỳ phù hợp với bạn. 

Bạn xem qua và gửi yêu cầu nhận mẫu trực tiếp qua link TikTok Shop dưới đây giúp mình nhé:

Link nhận mẫu thử:
https://vt.tiktok.com/ZS9joJKG15E2F-ChXM1/

Thao tác nhận mẫu rất đơn giản: bạn chỉ cần truy cập vào link sản phẩm và nhấn nút 'Yêu cầu mẫu' trực tiếp trên giao diện TikTok Shop.

Sau khi hoàn tất, nhờ bạn chụp lại màn hình mẫu sản phẩm đã chọn gửi giúp mình nhé. Việc này giúp mình chủ động đối soát và báo bộ phận kho ưu tiên đóng hàng gửi đến bạn nhanh nhất có thể""",
    
    # Lan 2
    "Không biết bạn đã nhận được tin nhắn sáng nay của mình chưa ạ? Bạn hỗ trợ gửi yêu cầu nhận mẫu nước giặt HARBJOEN sớm để bên mình giữ slot mẫu cho bạn nhé. Lúc nào bạn thao tác thành công hãy báo mình ngay để mình gửi thông tin cho kho chuyển hàng sớm nhất có thể nhé. Cảm ơn bạn nhiều",
    
    # Lan 3
    "Chào {name}, mình nhắc lại một chút về nước giặt mẫu HARBJOEN. Hiện tại kho đang bắt đầu đóng hàng cho đợt chiến dịch này rồi, bạn gửi yêu cầu ngay để không bị trễ lịch lên clip nhé",
    
    # Lan 4
    "Bạn ơi, mình vẫn chưa thấy yêu cầu mẫu từ bạn trên hệ thống TikTok Shop. Không biết bạn có gặp khó khăn gì trong lúc thao tác gửi yêu cầu nước giặt HARBJOEN không nhỉ?",
    
    # Lan 5
    "{name} hỗ trợ gửi yêu cầu mẫu trong sáng nay giúp mình nhé. Đây là đợt nước giặt mẫu cuối cùng của tuần này rồi, nếu trễ thì phải đợi sang tuần sau bên mình mới gửi hàng được đó. Cần hỗ trợ nhắn mình nhé!",
    
    # Lan 6
    "Chào bạn, đây là tin nhắn nhắc nhở cuối cùng về việc gửi yêu cầu mẫu nước giặt HARBJOEN cho chiến dịch lần này. Nếu hết hôm nay hệ thống vẫn chưa nhận được yêu cầu, bên mình xin phép sẽ tạm dừng hợp tác để dành slot cho các bạn khác. Rất mong nhận được phản hồi từ bạn!"
]
# --- BỘ TỪ KHÓA DỰ ÁN ĐỒNG HỒ CILOA ---
DEFAULT_KEYWORDS_CILOA = [
    # --- Nhóm Đồng Hồ (Watch Niche) ---
    "review đồng hồ", "review đồng hồ tiktok", "review đồng hồ nam", "review đồng hồ nữ",
    "review đồng hồ giá rẻ", "review đồng hồ dưới 500k", "review đồng hồ dưới 1 triệu",
    "review đồng hồ local brand", "review đồng hồ casio", "review đồng hồ cặp",
    "đánh giá đồng hồ", "test đồng hồ", "so sánh đồng hồ", "trên tay đồng hồ",
    "unbox đồng hồ", "mở hộp đồng hồ", "đập hộp đồng hồ",
    "đồng hồ nên mua", "đồng hồ đáng mua", "top đồng hồ giá rẻ",
    "đồng hồ nam đẹp", "đồng hồ nữ đẹp", "đồng hồ nam giá rẻ", "đồng hồ nữ giá rẻ",
    "đồng hồ cặp giá rẻ", "đồng hồ thời trang", "đồng hồ công sở",
    "đồng hồ chống nước", "đồng hồ dây da", "đồng hồ dây kim loại",
    "đồng hồ cơ",
    "đồng hồ điện tử", "đồng hồ thể thao", "đồng hồ đôi", "đồng hồ hot trend",
    "đồng hồ tiktok shop", "đồng hồ bán chạy tiktok", "đồng hồ bán chạy tiktok shop",
    "affiliate đồng hồ", "KOC đồng hồ", "booking KOC đồng hồ",
    "livestream đồng hồ", "live bán đồng hồ", "video review đồng hồ", "creator đồng hồ",
    "phối đồ với đồng hồ", "đồng hồ làm quà tặng", "đồng hồ quà tặng",
    "đồng hồ dưới 300k", "đồng hồ dưới 2 triệu",

    # --- Nhóm Thời Trang Lịch Sự (Elegant & Formal Fashion) ---
    "review thời trang thanh lịch", 
    "thời trang công sở tiktok shop", "outfit lịch sự hot trend", 
    "top đồ công sở nên mua", "thời trang lịch sự local brand", "phối đồ phong cách thanh lịch", 
    "cách chọn đồ lịch sự cho nam", "thời trang công sở nữ đẹp", "phối đồ công sở lịch sự", 
    "outfit đi tiệc sang trọng", "thời trang phong cách minimalism", "set đồ sang xịn mịn", 
    "nâng tầm outfit thanh lịch", "áo sơ mi nam công sở", "váy công sở nữ đẹp", 
    "quần tây ống suông", "áo vest nam lịch lãm", "áo blazer nữ thanh lịch", "đầm dáng dài lịch sự", 
    "set đồ vest hot trend", "giày tây thời trang", "set đồ đôi thanh lịch", 
    "affiliate thời trang công sở", "KOC thời trang thanh lịch", "booking KOC thời trang lịch sự", 
    "thời trang công sở bán chạy tiktok", "set đồ lịch sự làm quà tặng"
]

# --- BỘ TỪ KHÓA DỰ ÁN BỘT GIẶT HARBJOEN ---
DEFAULT_KEYWORDS_BOT_GIAT = [
   # 1. Nhóm Thiết bị giặt giũ & Chăm sóc quần áo (Gần nhất)
    "máy giặt", "máy giặt cửa trước", "máy giặt cửa trên", "máy giặt sấy", 
    "máy sấy quần áo", "tủ sấy quần áo", "bàn ủi hơi nước", "bàn là cây", 
    "máy cắt lông xù quần áo", "giàn phơi thông minh", "kệ để máy giặt",
    
    # 2. Nhóm Vệ sinh thiết bị & Khu vực giặt đồ
    "viên tẩy lồng giặt", "bột vệ sinh máy giặt", "cách vệ sinh máy giặt",
    "nước lau sàn", "chổi lau nhà", "cây lau nhà tự vắt", "máy hút bụi cầm tay",
    
    # 3. Nhóm Tiện ích phòng tắm & Giặt là (Hành vi mua kèm)
    "giỏ đựng quần áo", "sọt đựng đồ bẩn", "móc treo quần áo", "túi lưới giặt đồ",
    "kẹp phơi đồ", "viên thơm quần áo", "giấy thơm quần áo",
    
    # 4. Từ khóa hành vi & Mẹo vặt liên quan
    "kinh nghiệm mua máy giặt", "review máy sấy quần áo", "mẹo giặt đồ bằng máy",
    "thiết kế góc giặt đồ", "decor phòng giặt", "gia dụng thông minh phòng tắm"
]