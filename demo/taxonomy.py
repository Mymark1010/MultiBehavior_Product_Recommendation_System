"""Simulated shop labels.

RetailRocket is anonymised: items have only a hashed category tree. To make the demo readable, every root
category gets a fictional department and every leaf category a fictional product type, assigned
deterministically (roots by item count, leaves by category id). Names, pictures, prices and departments are
therefore labels, not facts; behaviors, sales counts and recommendations are real.

Each product type is ``(Vietnamese name, emoji, English photo query, price low, price high)``; prices are in
thousands of VND and only illustrate the shop (the original price property is hashed and never used).
"""
from __future__ import annotations

STORE_NAME = "Phiên Chợ Số"
STORE_TAGLINE = "Sàn thương mại điện tử giả lập cho demo hệ gợi ý theo phiên"
DISCLAIMER = ("Dữ liệu RetailRocket đã ẩn danh. Tên, ảnh, giá và ngành hàng là nhãn giả lập gán cố định theo "
              "categoryid (ảnh minh họa từ kho ảnh Creative Commons); hành vi, lượt bán và gợi ý là thật.")

DEPARTMENTS = [
    ("Điện tử & Âm thanh", "#2563eb", [
        ("Tai nghe", "🎧", "headphones", 150, 4500), ("Loa bluetooth", "🔊", "bluetooth speaker", 250, 6000),
        ("Máy ảnh", "📷", "digital camera", 3500, 45000), ("Tivi", "📺", "television living room", 4500, 40000),
        ("Đồng hồ thông minh", "⌚", "smartwatch", 900, 12000), ("Micro", "🎙️", "microphone", 200, 5000),
        ("Máy chơi game", "🎮", "game controller", 800, 15000), ("Sạc & cáp", "🔌", "usb cable", 49, 450)]),
    ("Thời trang", "#db2777", [
        ("Áo thun", "👕", "t-shirt", 99, 450), ("Váy", "👗", "dress fashion", 199, 1500),
        ("Quần jean", "👖", "jeans", 249, 1200), ("Áo khoác", "🧥", "jacket", 299, 2500),
        ("Giày thể thao", "👟", "sneakers", 399, 3500), ("Túi xách", "👜", "handbag", 299, 4000),
        ("Mũ", "🧢", "baseball cap", 79, 450), ("Kính mát", "🕶️", "sunglasses", 149, 3000)]),
    ("Nhà cửa & Đời sống", "#ea580c", [
        ("Ghế sofa", "🛋️", "sofa", 3500, 30000), ("Đèn ngủ", "💡", "table lamp", 150, 1500),
        ("Gối", "🛏️", "pillows bed", 99, 800), ("Đồng hồ treo tường", "🕰️", "wall clock", 150, 1500),
        ("Chậu cây", "🪴", "potted plant", 59, 900), ("Rèm cửa", "🪟", "curtains window", 250, 3000),
        ("Khung ảnh", "🖼️", "picture frame", 49, 600), ("Nến thơm", "🕯️", "scented candle", 79, 650)]),
    ("Máy tính & Văn phòng", "#0891b2", [
        ("Laptop", "💻", "laptop", 9000, 45000), ("Bàn phím", "⌨️", "computer keyboard", 250, 4000),
        ("Chuột", "🖱️", "computer mouse", 120, 2500), ("Máy in", "🖨️", "printer", 1800, 12000),
        ("Ổ cứng", "💾", "external hard drive", 900, 6000), ("Màn hình", "🖥️", "computer monitor", 2500, 20000),
        ("Sổ tay", "📓", "notebook journal", 35, 350), ("Bút ký", "🖊️", "fountain pen", 59, 2500)]),
    ("Điện gia dụng", "#16a34a", [
        ("Nồi cơm điện", "🍚", "rice cooker", 600, 5000), ("Máy pha cà phê", "☕", "espresso machine", 1500, 25000),
        ("Lò vi sóng", "🍱", "microwave oven", 1300, 7000), ("Máy giặt", "🧺", "washing machine", 5000, 22000),
        ("Quạt điện", "🌀", "electric fan", 350, 3500), ("Bàn ủi", "👔", "clothes iron", 250, 2500),
        ("Máy hút bụi", "🧹", "vacuum cleaner", 1200, 15000), ("Ấm siêu tốc", "🫖", "electric kettle", 200, 1500)]),
    ("Sức khỏe & Làm đẹp", "#c026d3", [
        ("Son môi", "💄", "lipstick", 99, 1200), ("Nước hoa", "🌸", "perfume bottle", 350, 5000),
        ("Kem dưỡng", "🧴", "skin cream jar", 120, 2000), ("Máy sấy tóc", "💨", "hair dryer", 250, 6000),
        ("Bàn chải điện", "🪥", "electric toothbrush", 350, 3500), ("Vitamin", "💊", "vitamins pills", 120, 900),
        ("Sữa rửa mặt", "🫧", "skincare bottles", 99, 700), ("Dầu gội", "🧼", "shampoo bottle", 79, 600)]),
    ("Thể thao & Dã ngoại", "#65a30d", [
        ("Xe đạp", "🚲", "bicycle", 2500, 25000), ("Bóng đá", "⚽", "soccer ball", 150, 1500),
        ("Lều cắm trại", "⛺", "camping tent", 700, 8000), ("Vợt cầu lông", "🏸", "badminton racket", 200, 3500),
        ("Thảm tập yoga", "🧘", "yoga mat", 150, 1500), ("Tạ tay", "🏋️", "dumbbells", 150, 2500),
        ("Ba lô", "🎒", "backpack", 250, 3000), ("Bình nước", "🥤", "water bottle", 79, 900)]),
    ("Mẹ & Bé", "#f59e0b", [
        ("Xe đẩy", "🚼", "baby stroller", 1500, 15000), ("Bình sữa", "🍼", "baby bottle", 99, 700),
        ("Gấu bông", "🧸", "teddy bear", 99, 1200), ("Đồ chơi xếp hình", "🧩", "toy blocks", 120, 2500),
        ("Quần áo trẻ em", "👶", "baby clothes", 79, 600), ("Tã giấy", "🧷", "diapers", 199, 900),
        ("Sách tranh", "📚", "children book", 49, 350), ("Ô tô đồ chơi", "🚗", "toy car", 79, 1500)]),
    ("Ô tô & Xe máy", "#475569", [
        ("Mũ bảo hiểm", "⛑️", "motorcycle helmet", 250, 5000), ("Lốp xe", "🛞", "car tire", 700, 5000),
        ("Camera hành trình", "📹", "dashcam car", 600, 5000), ("Dầu nhớt", "🛢️", "motor oil", 99, 900),
        ("Đèn xe", "🔦", "car headlight", 199, 3500), ("Phụ kiện xe", "🔧", "car interior", 79, 1500)]),
    ("Thực phẩm & Đồ uống", "#b45309", [
        ("Cà phê", "☕", "coffee beans", 79, 600), ("Trà", "🍵", "tea leaves", 59, 900),
        ("Bánh quy", "🍪", "cookies", 39, 300), ("Hạt dinh dưỡng", "🥜", "nuts almonds", 79, 600),
        ("Nước trái cây", "🧃", "fruit juice", 25, 250), ("Sô-cô-la", "🍫", "chocolate bar", 35, 400)]),
    ("Nhà bếp", "#dc2626", [
        ("Chảo chống dính", "🍳", "frying pan", 150, 1500), ("Bộ dao", "🔪", "kitchen knife", 150, 3500),
        ("Hộp đựng thực phẩm", "🥡", "food storage containers", 79, 600), ("Bộ bát đĩa", "🍽️", "plates dinnerware", 199, 2500),
        ("Cốc sứ", "🍶", "ceramic mug", 49, 350), ("Thớt gỗ", "🪵", "cutting board", 79, 600)]),
    ("Sách & Văn phòng phẩm", "#7c3aed", [
        ("Sách", "📘", "books", 59, 450), ("Bút chì màu", "🖍️", "colored pencils", 39, 450),
        ("Lịch bàn", "📅", "desk calendar", 39, 250), ("Kéo", "✂️", "scissors", 25, 250),
        ("Bìa hồ sơ", "📁", "file folders", 15, 150)]),
    ("Thú cưng", "#a16207", [
        ("Thức ăn cho chó", "🦴", "dog food", 99, 1500), ("Đồ chơi cho mèo", "🐟", "cat toy", 39, 450),
        ("Ổ nằm thú cưng", "🐶", "pet bed", 199, 2500), ("Vòng cổ", "🐾", "dog collar leash", 49, 450)]),
    ("Dụng cụ & Sửa chữa", "#525252", [
        ("Máy khoan", "🛠️", "power drill", 450, 4500), ("Bộ tua vít", "🪛", "screwdriver set", 99, 1200),
        ("Thước đo", "📏", "tape measure", 39, 350), ("Búa", "🔨", "hammer tool", 59, 450)]),
    ("Vườn & Ngoài trời", "#15803d", [
        ("Hạt giống", "🌱", "seedlings", 15, 120), ("Bình tưới", "🚿", "watering can", 59, 450),
        ("Ghế xếp", "🪑", "folding chair", 150, 1500), ("Đèn vườn", "🏮", "garden lights", 99, 900)]),
    ("Nhạc cụ", "#9333ea", [
        ("Đàn guitar", "🎸", "acoustic guitar", 900, 15000), ("Đàn phím", "🎹", "piano keyboard", 1500, 25000),
        ("Trống", "🥁", "drum kit", 1200, 20000), ("Kèn", "🎺", "trumpet", 1200, 15000)]),
    ("Đồng hồ & Trang sức", "#ca8a04", [
        ("Đồng hồ đeo tay", "⌚", "wristwatch", 500, 25000), ("Nhẫn", "💍", "ring jewelry", 300, 15000),
        ("Vòng tay", "📿", "bracelet", 150, 5000), ("Dây chuyền", "💎", "necklace", 250, 12000)]),
    ("Quà tặng & Lưu niệm", "#e11d48", [
        ("Hộp quà", "🎁", "gift box", 49, 900), ("Thiệp", "💌", "greeting card", 15, 120),
        ("Bóng bay", "🎈", "balloons", 25, 250)]),
    ("Du lịch & Hành lý", "#0d9488", [
        ("Vali", "🧳", "suitcase", 700, 6000), ("Gối cổ", "😴", "travel pillow", 99, 450),
        ("Ô dù", "☂️", "umbrella", 79, 600)]),
    ("Điện thoại & Phụ kiện", "#1d4ed8", [
        ("Điện thoại", "📱", "smartphone", 2500, 35000), ("Ốp lưng", "📲", "phone case", 49, 450),
        ("Cáp sạc", "🔌", "usb cable", 49, 350)]),
    ("Văn hóa & Giải trí", "#be123c", [
        ("Đĩa than", "💿", "vinyl record", 350, 1500), ("Máy chiếu", "📽️", "projector", 2500, 20000),
        ("Bộ trò chơi", "🎲", "board game", 199, 1500)]),
    ("Nghệ thuật & Thủ công", "#0e7490", [
        ("Màu vẽ", "🎨", "paint brushes", 59, 900), ("Len đan", "🧶", "yarn", 39, 300),
        ("Kim chỉ", "🪡", "sewing kit", 39, 350)]),
    ("Chăm sóc nhà cửa", "#4d7c0f", [
        ("Nước giặt", "🧴", "laundry detergent", 99, 450), ("Khăn lau", "🧽", "cleaning sponge", 25, 150),
        ("Thùng rác", "🗑️", "trash can", 99, 900)]),
    ("Đồ điện thông minh", "#4338ca", [
        ("Ổ cắm thông minh", "🔌", "smart plug", 150, 600), ("Camera an ninh", "📡", "security camera", 450, 3500),
        ("Bóng đèn LED", "💡", "led light bulb", 39, 450)]),
    ("Sưu tầm", "#78716c", [
        ("Tem", "📮", "postage stamps", 25, 900), ("Mô hình", "🗿", "figurine", 199, 3500),
        ("Tiền xu", "🪙", "old coins", 99, 3500)]),
]
# Items without any categoryid record: a general department; the type is spread by itemid (label only).
OTHER_DEPARTMENT = ("Hàng tổng hợp", "#64748b", [
    ("Hộp đựng đồ", "📦", "storage box", 59, 600), ("Đèn pin", "🔦", "flashlight", 79, 900),
    ("Móc khóa", "🔑", "keychain", 25, 250), ("Gương", "🪞", "wall mirror", 199, 2500),
    ("Giỏ mây", "🧺", "wicker basket", 99, 900), ("Bình hoa", "🏺", "flower vase", 99, 1500),
    ("Khăn tắm", "🛁", "bath towels", 79, 600), ("Dép đi trong nhà", "🩴", "slippers", 59, 450)])

# Neutral descriptors used to vary the simulated product names (no brand names).
DESCRIPTORS = ["tiêu chuẩn", "cao cấp", "phổ thông", "thế hệ mới", "bản đặc biệt", "thiết kế hiện đại",
               "phong cách cổ điển", "bản nâng cấp"]

BEHAVIOR_LABEL = {"view": "Xem", "addtocart": "Thêm giỏ", "transaction": "Mua"}


def all_types():
    """``[(dept index, type index, spec)]`` of every product type, the general department last (index = len)."""
    out = [(d, t, spec) for d, (_, _, types) in enumerate(DEPARTMENTS) for t, spec in enumerate(types)]
    out += [(len(DEPARTMENTS), t, spec) for t, spec in enumerate(OTHER_DEPARTMENT[2])]
    return out


def type_key(dept: int, type_idx: int) -> str:
    return f"d{dept:02d}t{type_idx}"
