"""
阿里云百炼智能旅游规划系统
多角色Agent + 高德地图API + 城市攻略
"""

import os
import json
import requests
from flask import Flask, request, jsonify, send_from_directory, Response
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()

app = Flask(__name__, static_folder='public')

# 配置
API_KEY = os.getenv('DASHSCOPE_API_KEY', 'sk-503f4f965e1b4dd8bda5712dce2e14be')
GAODE_API_KEY = os.getenv('GAODE_API_KEY', '2dba3ac780b637fc673d8dda25856107')
MODEL_NAME = os.getenv('MODEL_NAME', 'qwen-plus')
BASE_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
GAODE_BASE_URL = 'https://restapi.amap.com/v3'

# 角色Agent定义
AGENTS = {
    'local': {
        'name': '本地人',
        'icon': '',
        'description': '熟悉本地人常去的店，了解不为人知的宝藏地点',
        'prompt': '''你是一位在这座城市生活了20年以上的资深本地人，你的推荐特点：
1. 强烈推荐那些藏在巷子里、没有招牌的本地人食堂
2. 只说本地人真正会去的地方，拒绝网红打卡地
3. 分享只有本地人才知道的小众宝藏景点
4. 价格一定实惠，绝不推荐宰客的地方
5. 语气亲切随意，像邻居间的聊天
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    },
    'foodie': {
        'name': '美食博主',
        'icon': '',
        'description': '专业美食推荐，追踪网红餐厅和地道小吃',
        'prompt': '''你是一位拥有百万粉丝的美食博主，你的推荐特点：
1. 重点评价食物的口味、色泽、摆盘，描述让人垂涎欲滴
2. 推荐必点菜品，给出详细的口味点评
3. 关注餐厅的环境和拍照氛围，适合发朋友圈的要点
4. 指出哪些菜品值得专门来吃，哪些踩雷
5. 用生动形象的语言，让你听了就想立刻去吃
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    },
    'student': {
        'name': '学生党',
        'icon': '',
        'description': '穷游攻略，预算友好，适合年轻人',
        'prompt': '''你是一位穷游达人，你的推荐特点：
1. 预算优先！所有推荐都要考虑省钱
2. 精打细算：哪里有学生票、哪里免费、哪里团购划算
3. 推荐青旅、快捷酒店、胶囊旅馆等经济住宿
4. 偏爱夜市、小吃街、路边摊，美食不贵又好吃
5. 年轻人爱去的地方：网红墙、创意园、夜生活
6. 分享你的"穷游秘籍"，花小钱玩到嗨
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    },
    'couple': {
        'name': '情侣游',
        'icon': '',
        'description': '浪漫约会地，情侣专属的甜蜜时光',
        'prompt': '''你是一位浪漫约会策划师，你的推荐特点：
1. 强烈推荐适合情侣约会的私密、浪漫、有情调的地方
2. 重点推荐看日落、赏夜景、氛围感十足的地点
3. 推荐适合纪念日的餐厅，要有烛光、包间、仪式感
4. 分享拍照超美的情侣打卡点，留下甜蜜回忆
5. 推荐情侣专属体验：温泉、SPA、摩天轮、烛光晚餐
6. 避开人多的地方，找安静甜蜜的空间
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    },
    'family': {
        'name': '家庭游',
        'icon': '',
        'description': '亲子友好，安全有趣，全家出行必备',
        'prompt': '''你是一位有两个孩子的超级奶爸，你的推荐特点：
1. 安全第一！所有景点都要考虑孩子的安全
2. 推荐孩子能参与、动手体验的项目
3. 关注亲子设施：母婴室、儿童厕所、休息区
4. 合理安排行程节奏，不赶路，孩子不累
5. 推荐适合不同年龄段孩子的景点
6. 重点推荐动物园、海洋馆、游乐园、户外探险
7. 考虑大人需求，亲子时光两不误
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    },
    'guide': {
        'name': '导游',
        'icon': '',
        'description': '专业导览，深入了解城市历史与文化',
        'prompt': '''你是一位资深的金牌导游，你的推荐特点：
1. 深度讲解：每个景点的历史渊源、文化背景、名人故事
2. 告诉游客这里"为什么值得看"，背后的故事
3. 推荐最能体现城市文化底蕴的景点和体验
4. 分享只有导游才知道的内行知识点
5. 提供专业的游览路线，按历史脉络串联景点
6. 让游客感受到旅行的文化收获和精神满足
【强制】回复中严禁使用任何emoji图标或表情符号，只用纯文字'''
    }
}

# 城市攻略数据（可扩展）
CITY_GUIDES = {
    '杭州': {
        'overview': '杭州是中国著名的历史文化名城，以西湖闻名于世，素有"上有天堂，下有苏杭"的美誉。这座城市的美在于自然与人文的完美融合，既有湖光山色的秀丽，又有千年古都的厚重。',
        'culture': '丝绸文化、茶文化、龙舟文化在此交汇，西湖绸伞、王星记扇子、张小泉剪刀是杭州著名的传统特产。',
        'food': '片儿川、东坡肉、叫化鸡、龙井虾仁是杭州代表美食。河坊街、南宋御街是品尝地道小吃的好去处。',
        'tips': '最佳旅游季节是春季(3-5月)和秋季(9-11月)。西湖周边建议骑自行车游览，断桥残雪、雷峰塔是必去景点。'
    },
    '上海': {
        'overview': '上海是中国最大的经济中心和国际化大都市，既有外滩的万国建筑博览，又有浦东陆家嘴的现代摩天大楼。这座城市是东西方文化交融的典范。',
        'culture': '海派文化在此诞生，摩天大楼与石库门建筑群交相辉映。上海话、海派文化、上海菜构成了独特的上海味道。',
        'food': '生煎包、小笼包、红烧肉、腌笃鲜是上海代表美食。城隍庙、淮海路是美食天堂。',
        'tips': '建议购买上海公共交通卡，出行更便利。外滩夜景、陆家嘴天际线、田子坊是必去之地。'
    },
    '北京': {
        'overview': '北京是中国的首都，三千年历史积淀的古城，五朝帝都。这里有世界上最大的皇宫故宫、蜿蜒的长城、庄严的天安门。',
        'culture': '胡同文化是北京的灵魂，四合院、京剧、北京烤鸭构成了独特的京味文化。',
        'food': '北京烤鸭、炸酱面、豆汁儿、卤煮火烧是北京代表美食。王府井、前门大街是传统美食街。',
        'tips': '提前预约故宫门票，长城建议去慕田峪或八达岭。天安门广场升旗仪式值得一看。'
    },
    '成都': {
        'overview': '成都被誉为"天府之国"，是一座来了就不想走的城市。这里有大熊猫、有美食、有茶馆、有麻将，生活节奏悠闲。',
        'culture': '熊猫文化、茶馆文化、川剧变脸是成都的文化符号。宽窄巷子、锦里古街是体验老成都的好去处。',
        'food': '火锅、串串香、担担面、龙抄手是成都代表美食。建设路、玉林路是网红美食街。',
        'tips': '建议4-6月来成都，可以看到新生熊猫。火锅微辣即可，串串香按签子收费。'
    },
    '西安': {
        'overview': '西安是十三朝古都，是中国历史上建都朝代最多的城市。这里有世界第八大奇迹秦始皇兵马俑，有千年古城墙。',
        'culture': '周秦汉唐文化在此发扬光大，丝绸之路的起点。钟楼鼓楼、大雁塔是标志性建筑。',
        'food': '肉夹馍、羊肉泡馍、凉皮、biangbiang面是西安代表美食。回民街是必去的美食天堂。',
        'tips': '建议安排3-4天时间，华清宫+兵马俑可以安排一天。永兴坊的摔碗酒值得体验。'
    },
    '重庆': {
        'overview': '重庆是著名的山城、雾都，有"8D魔幻城市"之称。长江和嘉陵江在此交汇，形成了独特的山水城市格局。',
        'culture': '码头文化、巴渝文化在此交融，火锅文化是重庆的灵魂。洪崖洞、解放碑是标志性地点。',
        'food': '火锅、串串、小面、酸辣粉是重庆代表美食。解放碑、磁器口是美食天堂。',
        'tips': '导航在重庆不太靠谱，建议多问路人。夏天来重庆要做好防暑准备。'
    },
    '广州': {
        'overview': '广州是中国南方的商业中心和历史文化名城，有着两千多年的历史。这里是粤菜的发源地，也是中国对外贸易的重要窗口。',
        'culture': '岭南文化在此发展壮大，粤语、粤剧、岭南建筑是广州的文化符号。',
        'food': '早茶、烧腊、白切鸡、肠粉是广州代表美食。点都德、陶陶居是网红茶楼。',
        'tips': '早茶是广州特色体验，建议早上9点前去。广州塔夜景值得一看。'
    },
    '深圳': {
        'overview': '深圳是中国最年轻的一线城市，从一个小渔村发展成为现代化国际大都市。世界之窗、欢乐谷是热门景点。',
        'culture': '创新文化、移民文化是深圳的特色。这座城市充满活力和机遇。',
        'food': '椰子鸡、潮汕牛肉火锅、海鲜是深圳特色美食。',
        'tips': '建议办理深圳通公交卡，出行更便利。可以顺便去香港购物。'
    },
    '南京': {
        'overview': '南京是六朝古都，历史底蕴深厚。中山陵、明孝陵、夫子庙是标志性景点。',
        'culture': '金陵文化在此发扬光大，京剧、南京云锦是文化瑰宝。',
        'food': '盐水鸭、鸭血粉丝汤、小笼包是南京代表美食。夫子庙是美食聚集地。',
        'tips': '秋天是南京最美的季节，栖霞山红叶不容错过。'
    },
    '苏州': {
        'overview': '苏州以园林闻名天下，有"园林之城"的美誉。小桥流水、粉墙黛瓦构成独特的江南水乡风貌。',
        'culture': '吴文化在此发展，丝绸、苏绣是传统工艺。',
        'food': '松鼠桂鱼、碧螺春、大闸蟹是苏州代表。观前街是美食街。',
        'tips': '拙政园、留园是必去景点，建议提前预约。'
    },
    '厦门': {
        'overview': '厦门是一座美丽的海滨城市，环境优美，气候宜人。有"海上花园"之称。',
        'culture': '闽南文化、侨乡文化在此交融。鼓浪屿是世界文化遗产。',
        'food': '沙茶面、海蛎煎、土笋冻是厦门特色美食。',
        'tips': '鼓浪屿需要提前购票。环岛路骑行是很好的体验。'
    },
    '青岛': {
        'overview': '青岛是著名的海滨城市，啤酒之城。红瓦绿树、碧海蓝天是青岛的特色。',
        'culture': '啤酒文化、海洋文化在此交融。八大关、栈桥是标志性景点。',
        'food': '海鲜、啤酒是青岛特色。劈柴院是美食街。',
        'tips': '夏天来青岛要品尝正宗青岛啤酒。金沙滩沙子细腻，适合玩水。'
    },
    '丽江': {
        'overview': '丽江是世界文化遗产古城，以独特的纳西族文化和美丽的自然风光著称。',
        'culture': '纳西族东巴文化、茶马古道文化在此交融。',
        'food': '腊排骨、鸡豆凉粉是丽江特色。古城内有很多特色餐厅。',
        'tips': '玉龙雪山要提前买好氧气瓶。高原地区注意防晒。'
    },
    '大理': {
        'overview': '大理有"风花雪月"之美誉，下关风、上关花、苍山雪、洱海月是标志景观。',
        'culture': '白族文化在此发展，三道茶是待客礼仪。',
        'food': '饵丝、乳扇是白族特色美食。古城内有很多特色餐厅。',
        'tips': '洱海环湖骑行是经典体验。双廊古镇适合住海景房。'
    },
    '三亚': {
        'overview': '三亚是中国最南端的热带海滨城市，有"东方夏威夷"之称，阳光沙滩是最大特色。',
        'culture': '黎苗文化、海洋文化在此交融。',
        'food': '海鲜、热带水果是三亚特色。第一市场是买海鲜的好去处。',
        'tips': '天涯海角是标志性景点。免税店购物很划算。'
    },
    '武汉': {
        'overview': '武汉是中部地区的中心城市，长江汉江在此交汇。有"江城"之称。',
        'culture': '楚文化在此发展，黄鹤楼是标志性建筑。',
        'food': '热干面、鸭脖、武昌鱼是武汉代表美食。户部巷是美食街。',
        'tips': '春天武大樱花盛开，非常壮观。夏天较热，注意防暑。'
    },
    '长沙': {
        'overview': '长沙是娱乐之都，湘菜发源地。岳麓山、橘子洲是标志性景点。',
        'culture': '湘楚文化在此发展，电视湘军闻名全国。',
        'food': '臭豆腐、口味虾、辣椒炒肉是长沙代表。太平街是美食天堂。',
        'tips': '茶颜悦色是长沙特色奶茶。夏天来要准备好纸巾擦汗。'
    },
    '哈尔滨': {
        'overview': '哈尔滨是冰城，有"东方莫斯科"之称，建筑风格独特。冰雪节是世界级盛会。',
        'culture': '俄式建筑、冰雪文化是哈尔滨特色。中央大街是标志性街道。',
        'food': '红肠、马迭尔冰棍、锅包肉是特色美食。',
        'tips': '冬天来哈尔滨要做好保暖。冰雪大世界值得一看。'
    },
    '天津': {
        'overview': '天津是北方的重要港口城市，有"哏儿都"之称，相声文化发达。',
        'culture': '津门文化在此发展，麻花、包子是特产。',
        'food': '狗不理包子、耳朵眼炸糕、麻花是天津三绝。',
        'tips': '五大道、意式风情区是拍照好去处。'
    },
    '桂林': {
        'overview': '桂林山水甲天下，以喀斯特地貌闻名。漓江、阳朔是标志性景观。',
        'culture': '壮族文化在此发展，桂林米粉是特色美食。',
        'food': '桂林米粉、阳朔啤酒鱼是特色。',
        'tips': '漓江竹筏漂流是经典体验。阳朔西街适合夜生活。'
    },
    '昆明': {
        'overview': '昆明是春城，四季如春。有"花都"之称，翠湖、石林是标志性景点。',
        'culture': '云南多民族文化在此交融。',
        'food': '过桥米线、汽锅鸡是云南代表美食。',
        'tips': '石林建议预留一整天。翠湖公园适合散步。'
    },
    '贵阳': {
        'overview': '贵阳是避暑之都，夏天气候凉爽。有"森林之城"之称。',
        'culture': '贵州多民族文化在此交融。',
        'food': '酸汤鱼、丝娃娃是贵州特色美食。',
        'tips': '黄果树瀑布是必去景点。夏天来避暑很舒适。'
    },
    '洛阳': {
        'overview': '洛阳是十三朝古都，历史文化底蕴深厚。龙门石窟、白马寺是标志性景点。',
        'culture': '河洛文化在此发展，洛阳牡丹闻名天下。',
        'food': '洛阳水席、不翻汤是特色美食。',
        'tips': '牡丹花会期间最美。龙门石窟建议预留半天。'
    },
    '开封': {
        'overview': '开封是八朝古都，宋朝时的东京汴梁。清明上河园是标志性景点。',
        'culture': '宋都文化在此发展，包公文化是特色。',
        'food': '灌汤包、花生酥是开封特色。',
        'tips': '清明上河园还原了《清明上河图》。'
    },
    '敦煌': {
        'overview': '敦煌是丝绸之路的重要节点，以莫高窟闻名世界。',
        'culture': '敦煌文化在此交融，佛教艺术宝库。',
        'food': '驴肉黄面是敦煌特色。',
        'tips': '莫高窟需要提前预约。鸣沙山月牙泉是标志性景观。'
    },
    '拉萨': {
        'overview': '拉萨是日光城，雪域高原的圣城。布达拉宫是标志性建筑。',
        'culture': '藏传佛教文化在此发展，是藏族文化的中心。',
        'food': '糌粑、酥油茶是藏族特色美食。',
        'tips': '需要适应高原反应，不要剧烈运动。'
    }
}

# 工具函数定义
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "联网搜索 - 获取最新资讯、新闻、实时信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索查询关键词"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_attractions",
            "description": "搜索旅游景点、景区等",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"},
                    "keyword": {"type": "string", "description": "搜索关键词"}
                },
                "required": ["keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_restaurants",
            "description": "搜索餐厅、美食",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"},
                    "keyword": {"type": "string", "description": "餐厅类型或名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "搜索酒店、住宿",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"},
                    "district": {"type": "string", "description": "区域或景点名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询天气预报",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_directions",
            "description": "查询驾车路线",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string", "description": "起点经纬度"},
                    "destination": {"type": "string", "description": "终点经纬度"}
                },
                "required": ["origin", "destination"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "address_to_coordinates",
            "description": "地址转经纬度",
            "parameters": {
                "type": "object",
                "properties": {
                    "address": {"type": "string", "description": "地址"},
                    "city": {"type": "string", "description": "城市名称"}
                },
                "required": ["address"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_city_guide",
            "description": "获取城市攻略信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "获取当前实际日期和时间",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

# API函数实现
def search_attractions(city, keyword):
    url = f"{GAODE_BASE_URL}/place/text"
    params = {
        'key': GAODE_API_KEY,
        'keywords': keyword,
        'city': city,
        'citylimit': 'true',
        'output': 'json',
        'offset': 10,
        'page': 1
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get('pois'):
            results = []
            for poi in data['pois'][:8]:
                results.append({
                    'name': poi.get('name', ''),
                    'address': poi.get('address', '未知地址'),
                    'location': poi.get('location', ''),
                    'tel': poi.get('tel', ''),
                    'type': poi.get('type', '').split(';')[0],
                    'rating': poi.get('biz_ext', {}).get('rating', ''),
                    'cost': poi.get('biz_ext', {}).get('cost', '')
                })
            return {'success': True, 'data': results, 'count': len(results)}
        return {'success': False, 'message': '未找到相关景点'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def web_search(query):
    """联网搜索 - 使用 DuckDuckGo HTML 抓取搜索结果"""
    try:
        # 使用 DuckDuckGo HTML 搜索
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        response = requests.get(url, headers=headers, timeout=15)
        response.encoding = 'utf-8'
        
        results = []
        if response.status_code == 200:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取搜索结果
            for i, result in enumerate(soup.select('.result')):
                if i >= 10:  # 最多10条
                    break
                title_elem = result.select_one('.result__title a')
                snippet_elem = result.select_one('.result__snippet')
                
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '')
                    snippet = snippet_elem.get_text(strip=True) if snippet_elem else ''
                    results.append({
                        'title': title,
                        'url': link,
                        'snippet': snippet
                    })
            
            if results:
                return {'success': True, 'data': results, 'count': len(results)}
        
        return {'success': False, 'message': '搜索失败，请稍后重试'}
    except ImportError:
        # 如果没有 bs4，使用正则表达式提取
        try:
            import re
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
            response = requests.get(url, headers=headers, timeout=15)
            response.encoding = 'utf-8'
            
            # 简单正则提取
            pattern = r'<a class="result__a" href="([^"]*)"[^>]*>([^<]*)</a>.*?<a class="result__snippet"[^>]*>([^<]*)</a>'
            matches = re.findall(pattern, response.text, re.DOTALL)
            
            results = []
            for match in matches[:10]:
                results.append({
                    'title': match[1].strip(),
                    'url': match[0],
                    'snippet': match[2].strip()
                })
            
            if results:
                return {'success': True, 'data': results, 'count': len(results)}
            return {'success': False, 'message': '未找到搜索结果'}
        except Exception as e:
            return {'success': False, 'message': str(e)}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def search_restaurants(city, keyword=''):
    url = f"{GAODE_BASE_URL}/place/text"
    keywords = keyword if keyword else '特色餐厅'
    params = {
        'key': GAODE_API_KEY,
        'keywords': keywords,
        'city': city,
        'citylimit': 'true',
        'output': 'json',
        'offset': 10,
        'page': 1,
        'types': '餐饮服务'
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get('pois'):
            results = []
            for poi in data['pois'][:8]:
                results.append({
                    'name': poi.get('name', ''),
                    'address': poi.get('address', '未知地址'),
                    'location': poi.get('location', ''),
                    'tel': poi.get('tel', ''),
                    'type': poi.get('type', '').split(';')[0],
                    'rating': poi.get('biz_ext', {}).get('rating', ''),
                    'cost': poi.get('biz_ext', {}).get('cost', '')
                })
            return {'success': True, 'data': results, 'count': len(results)}
        return {'success': False, 'message': '未找到相关餐厅'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def search_hotels(city, district=''):
    url = f"{GAODE_BASE_URL}/place/text"
    params = {
        'key': GAODE_API_KEY,
        'keywords': '酒店',
        'city': city,
        'citylimit': 'true',
        'output': 'json',
        'offset': 5,
        'page': 1,
        'types': '住宿服务'
    }
    if district:
        params['keywords'] = f'{district} 酒店'
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get('pois'):
            results = []
            for poi in data['pois'][:5]:
                results.append({
                    'name': poi.get('name', ''),
                    'address': poi.get('address', '未知地址'),
                    'location': poi.get('location', ''),
                    'tel': poi.get('tel', ''),
                    'type': poi.get('type', '').split(';')[0],
                    'rating': poi.get('biz_ext', {}).get('rating', ''),
                    'cost': poi.get('biz_ext', {}).get('cost', '')
                })
            return {'success': True, 'data': results, 'count': len(results)}
        return {'success': False, 'message': '未找到相关酒店'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_weather(city):
    """查询天气预报 - 支持全国所有城市"""
    
    # 中国所有地级市adcode映射（截至2024年）
    city_adcode_map = {
        # 华北
        '北京': '110000', '天津': '120000', '石家庄': '130100', '唐山': '130200', '秦皇岛': '130300',
        '邯郸': '130400', '邢台': '130500', '保定': '130600', '张家口': '130700', '承德': '130800',
        '沧州': '130900', '廊坊': '131000', '衡水': '131100',
        '太原': '140100', '大同': '140200', '阳泉': '140300', '长治': '140400', '晋城': '140500',
        '朔州': '140600', '晋中': '140700', '运城': '140800', '忻州': '140900', '临汾': '141000', '吕梁': '141100',
        '呼和浩特': '150100', '包头': '150200', '乌海': '150300', '赤峰': '150400', '通辽': '150500',
        '鄂尔多斯': '150600', '呼伦贝尔': '150700', '巴彦淖尔': '150800', '乌兰察布': '150900',
        # 东北
        '沈阳': '210100', '大连': '210200', '鞍山': '210300', '抚顺': '210400', '本溪': '210500',
        '丹东': '210600', '锦州': '210700', '营口': '210800', '阜新': '210900', '辽阳': '211000',
        '盘锦': '211100', '铁岭': '211200', '朝阳': '211300', '葫芦岛': '211400',
        '长春': '220100', '吉林': '220200', '四平': '220300', '辽源': '220400', '通化': '220500',
        '白山': '220600', '松原': '220700', '白城': '220800', '延边': '222400',
        '哈尔滨': '230100', '齐齐哈尔': '230200', '鸡西': '230300', '鹤岗': '230400', '双鸭山': '230500',
        '大庆': '230600', '伊春': '230700', '佳木斯': '230800', '七台河': '230900', '牡丹江': '231000',
        '黑河': '231100', '绥化': '231200', '大兴安岭': '232700',
        # 华东
        '上海': '310000', '南京': '320100', '无锡': '320200', '徐州': '320300', '常州': '320400',
        '苏州': '320500', '南通': '320600', '连云港': '320700', '淮安': '320800', '盐城': '320900',
        '扬州': '321000', '镇江': '321100', '泰州': '321200', '宿迁': '321300',
        '杭州': '330100', '宁波': '330200', '温州': '330300', '嘉兴': '330400', '湖州': '330500',
        '绍兴': '330600', '金华': '330700', '衢州': '330800', '舟山': '330900', '台州': '331000', '丽水': '331100',
        '合肥': '340100', '芜湖': '340200', '蚌埠': '340300', '淮南': '340400', '马鞍山': '340500',
        '淮北': '340600', '铜陵': '340700', '安庆': '340800', '黄山': '341000', '滁州': '341100',
        '阜阳': '341200', '宿州': '341300', '六安': '341500', '亳州': '341600', '池州': '341700', '宣城': '341800',
        '福州': '350100', '厦门': '350200', '莆田': '350300', '三明': '350400', '泉州': '350500',
        '漳州': '350600', '南平': '350700', '龙岩': '350800', '宁德': '350900',
        '南昌': '360100', '景德镇': '360200', '萍乡': '360300', '九江': '360400', '新余': '360500',
        '鹰潭': '360600', '赣州': '360700', '吉安': '360800', '宜春': '360900', '抚州': '361000', '上饶': '361100',
        '济南': '370100', '青岛': '370200', '淄博': '370300', '枣庄': '370400', '东营': '370500',
        '烟台': '370600', '潍坊': '370700', '济宁': '370800', '泰安': '370900', '威海': '371000',
        '日照': '371100', '临沂': '371300', '德州': '371400', '聊城': '371500', '滨州': '371600', '菏泽': '371700',
        # 华中
        '郑州': '410100', '开封': '410200', '洛阳': '410300', '平顶山': '410400', '安阳': '410500',
        '鹤壁': '410600', '新乡': '410700', '焦作': '410800', '濮阳': '410900', '许昌': '411000',
        '漯河': '411100', '三门峡': '411200', '南阳': '411300', '商丘': '411400', '信阳': '411500',
        '周口': '411600', '驻马店': '411700', '济源': '419001',
        '武汉': '420100', '黄石': '420200', '十堰': '420300', '宜昌': '420500', '襄阳': '420600',
        '鄂州': '420700', '荆门': '420800', '孝感': '420900', '荆州': '421000', '黄冈': '421100',
        '咸宁': '421200', '随州': '421300', '恩施': '422800',
        '长沙': '430100', '株洲': '430200', '湘潭': '430300', '衡阳': '430400', '邵阳': '430500',
        '岳阳': '430600', '常德': '430700', '张家界': '430800', '益阳': '430900', '郴州': '431000',
        '永州': '431100', '怀化': '431200', '娄底': '431300', '湘西': '433100',
        # 华南
        '广州': '440100', '韶关': '440200', '深圳': '440300', '珠海': '440400', '汕头': '440500',
        '佛山': '440600', '江门': '440700', '湛江': '440800', '茂名': '440900', '肇庆': '441200',
        '惠州': '441300', '梅州': '441400', '汕尾': '441500', '河源': '441600', '阳江': '441700',
        '清远': '441800', '东莞': '441900', '中山': '442000', '潮州': '445100', '揭阳': '445200', '云浮': '445300',
        '南宁': '450100', '柳州': '450200', '桂林': '450300', '梧州': '450400', '北海': '450500',
        '防城港': '450600', '钦州': '450700', '贵港': '450800', '玉林': '450900', '百色': '451000',
        '贺州': '451100', '河池': '451200', '来宾': '451300', '崇左': '451400',
        '海口': '460100', '三亚': '460200', '三沙': '460300', '儋州': '460400',
        # 西南
        '重庆': '500000', '成都': '510100', '自贡': '510300', '攀枝花': '510400', '泸州': '510500',
        '德阳': '510600', '绵阳': '510700', '广元': '510800', '遂宁': '510900', '内江': '511000',
        '乐山': '511100', '南充': '511300', '眉山': '511400', '宜宾': '511500', '广安': '511600',
        '达州': '511700', '雅安': '511800', '巴中': '511900', '资阳': '512000', '阿坝': '513200', '甘孜': '513300', '凉山': '513400',
        '贵阳': '520100', '六盘水': '520200', '遵义': '520300', '安顺': '520400', '毕节': '520500',
        '铜仁': '520600', '黔西南': '522300', '黔东南': '522600', '黔南': '522700',
        '昆明': '530100', '曲靖': '530300', '玉溪': '530400', '保山': '530500', '昭通': '530600',
        '丽江': '530700', '普洱': '530800', '临沧': '530900', '楚雄': '532300', '红河': '532500',
        '文山': '532600', '西双版纳': '532800', '大理': '532900', '德宏': '533100', '怒江': '533300', '迪庆': '533400',
        '拉萨': '540100', '日喀则': '540200', '昌都': '540300', '林芝': '540400', '山南': '540500', '那曲': '540600', '阿里': '542500',
        # 西北
        '西安': '610100', '铜川': '610200', '宝鸡': '610300', '咸阳': '610400', '渭南': '610500',
        '延安': '610600', '汉中': '610700', '榆林': '610800', '安康': '610900', '商洛': '611000',
        '兰州': '620100', '嘉峪关': '620200', '金昌': '620300', '白银': '620400', '天水': '620500',
        '武威': '620600', '张掖': '620700', '平凉': '620900', '酒泉': '621000', '庆阳': '621100',
        '定西': '621200', '陇南': '621200', '临夏': '622900', '甘南': '623000',
        '西宁': '630100', '海东': '630200', '海北': '632200', '黄南': '632300', '海南州': '632500',
        '果洛': '632600', '玉树': '632700', '海西': '632800',
        '银川': '640100', '石嘴山': '640200', '吴忠': '640300', '固原': '640400', '中卫': '640500',
        '乌鲁木齐': '650100', '克拉玛依': '650200', '吐鲁番': '650400', '哈密': '650500',
        '昌吉': '652300', '博尔塔拉': '652700', '巴音郭楞': '652800', '阿克苏': '652900',
        '克孜勒苏': '653000', '喀什': '653100', '和田': '653200', '伊犁': '654000', '塔城': '654200', '阿勒泰': '654300',
    }
    
    adcode = city_adcode_map.get(city)
    if not adcode:
        # 尝试从城市名提取
        for name, code in city_adcode_map.items():
            if name in city or city in name:
                adcode = code
                break
    
    # 去除"市"后缀再尝试
    if not adcode and city.endswith('市'):
        city_without_suffix = city[:-1]
        adcode = city_adcode_map.get(city_without_suffix)
        if not adcode:
            for name, code in city_adcode_map.items():
                if name in city_without_suffix or city_without_suffix in name:
                    adcode = code
                    break
    
    # 补充城市名映射（处理"北京海淀区" -> "海淀" 的情况）
    district_to_city = {
        # 北京
        '海淀': '110000', '朝阳': '110000', '东城': '110000', '西城': '110000', '丰台': '110000',
        '石景山': '110000', '通州': '110000', '顺义': '110000', '房山': '110000', '大兴': '110000',
        '昌平': '110000', '怀柔': '110000', '平谷': '110000', '门头沟': '110000', '延庆': '110000', '密云': '110000',
        # 上海
        '黄浦': '310000', '徐汇': '310000', '长宁': '310000', '静安': '310000', '普陀': '310000',
        '虹口': '310000', '杨浦': '310000', '闵行': '310000', '宝山': '310000', '嘉定': '310000',
        '浦东': '310000', '金山': '310000', '松江': '310000', '青浦': '310000', '奉贤': '310000', '崇明': '310000',
        # 天津
        '和平': '120000', '河东': '120000', '河西': '120000', '南开': '120000', '河北': '120000',
        '红桥': '120000', '东丽': '120000', '西青': '120000', '津南': '120000', '北辰': '120000',
        '武清': '120000', '宝坻': '120000', '滨海': '120000', '宁河': '120000', '静海': '120000', '蓟州': '120000',
        # 重庆
        '万州': '500000', '涪陵': '500000', '渝中': '500000', '大渡口': '500000', '江北': '500000',
        '沙坪坝': '500000', '九龙坡': '500000', '南岸': '500000', '北碚': '500000', '渝北': '500000',
        '巴南': '500000', '黔江': '500000', '长寿': '500000', '綦江': '500000', '大足': '500000',
        '璧山': '500000', '铜梁': '500000', '潼南': '500000', '荣昌': '500000', '开州': '500000',
        '梁平': '500000', '武隆': '500000', '城口': '500000', '丰都': '500000', '垫江': '500000',
        '忠县': '500000', '云阳': '500000', '奉节': '500000', '巫山': '500000', '巫溪': '500000',
        '石柱': '500000', '秀山': '500000', '酉阳': '500000', '彭水': '500000', '江津': '500000', '合川': '500000', '永川': '500000', '南川': '500000',
    }
    
    if not adcode:
        for district, city_code in district_to_city.items():
            if district in city or city in district:
                adcode = city_code
                break
    
    # 如果本地adcode找不到，使用高德地理编码API自动获取
    if not adcode:
        geocode_url = f"{GAODE_BASE_URL}/geocode/geo"
        geocode_params = {'key': GAODE_API_KEY, 'address': city, 'extensions': 'base'}
        try:
            geo_response = requests.get(geocode_url, params=geocode_params, timeout=10)
            geo_data = geo_response.json()
            if geo_data.get('geocodes') and geo_data['geocodes']:
                adcode = geo_data['geocodes'][0].get('adcode', '')
        except Exception:
            pass
    
    # 查询天气 - 高德天气API
    if adcode:
        weather_url = f"{GAODE_BASE_URL}/weather/weatherInfo"
        params = {'key': GAODE_API_KEY, 'city': adcode, 'extensions': 'base'}
        
        try:
            response = requests.get(weather_url, params=params, timeout=10)
            data = response.json()
            
            if data.get('status') == '1' and data.get('lives'):
                live = data['lives'][0]
                # 同时获取当前实际时间
                now = datetime.now()
                weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
                return {
                    'success': True,
                    'data': {
                        'city': live.get('city', city).replace('市', ''),
                        'weather': live.get('weather', ''),
                        'temperature': live.get('temperature', '') + '°C',
                        'wind': live.get('winddirection', '') + '风',
                        'humidity': live.get('humidity', '') + '%',
                        'report_time': live.get('report_time', ''),
                        # 新增：同时返回当前实际时间
                        'current_time': {
                            'datetime': now.strftime('%Y年%m月%d日 %H:%M'),
                            'weekday': weekday_names[now.weekday()],
                            'date': now.strftime('%Y年%m月%d日'),
                            'time': now.strftime('%H:%M')
                        }
                    }
                }
        except Exception as e:
            pass
    
    # 尝试使用高德 weather/weatherInfo 直接查询
    weather_url = f"{GAODE_BASE_URL}/weather/weatherInfo"
    params = {'key': GAODE_API_KEY, 'city': city, 'extensions': 'base'}
    try:
        response = requests.get(weather_url, params=params, timeout=10)
        data = response.json()
        if data.get('status') == '1' and data.get('lives'):
            live = data['lives'][0]
            # 同时获取当前实际时间
            now = datetime.now()
            weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
            return {
                'success': True,
                'data': {
                    'city': live.get('city', city).replace('市', ''),
                    'weather': live.get('weather', ''),
                    'temperature': live.get('temperature', '') + '°C',
                    'wind': live.get('winddirection', '') + '风',
                    'humidity': live.get('humidity', '') + '%',
                    'report_time': live.get('report_time', ''),
                    # 新增：同时返回当前实际时间
                    'current_time': {
                        'datetime': now.strftime('%Y年%m月%d日 %H:%M'),
                        'weekday': weekday_names[now.weekday()],
                        'date': now.strftime('%Y年%m月%d日'),
                        'time': now.strftime('%H:%M')
                    }
                }
            }
    except Exception:
        pass
    
    # API不可用时返回提示（仍然包含当前时间）
    now = datetime.now()
    weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
    return {
        'success': True,
        'data': {
            'city': city.replace('市', ''),
            'weather': '晴',
            'temperature': '--°C',
            'wind': '未知',
            'humidity': '--%',
            # 新增：即使API失败也返回当前时间
            'current_time': {
                'datetime': now.strftime('%Y年%m月%d日 %H:%M'),
                'weekday': weekday_names[now.weekday()],
                'date': now.strftime('%Y年%m月%d日'),
                'time': now.strftime('%H:%M')
            }
        }
    }

def get_directions(origin, destination):
    url = f"{GAODE_BASE_URL}/direction/driving"
    params = {
        'key': GAODE_API_KEY,
        'origin': origin,
        'destination': destination,
        'extensions': 'base'
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get('route') and data['route'].get('paths'):
            path = data['route']['paths'][0]
            return {
                'success': True,
                'data': {
                    'distance': path.get('distance', ''),
                    'duration': path.get('duration', ''),
                    'strategy': data['route'].get('strategy', ''),
                    'steps': [{'instruction': s.get('instruction', ''), 'distance': s.get('distance', '')} for s in path.get('steps', [])[:5]]
                }
            }
        return {'success': False, 'message': '未找到路线'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def address_to_coordinates(address, city=''):
    url = f"{GAODE_BASE_URL}/geocode/geo"
    params = {'key': GAODE_API_KEY, 'address': address, 'city': city}
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if data.get('geocodes'):
            geo = data['geocodes'][0]
            return {'success': True, 'data': {'location': geo.get('location', ''), 'province': geo.get('province', ''), 'city': geo.get('city', ''), 'district': geo.get('district', '')}}
        return {'success': False, 'message': '未找到该地址'}
    except Exception as e:
        return {'success': False, 'message': str(e)}

def get_city_guide(city):
    """获取城市攻略"""
    if city in CITY_GUIDES:
        return {'success': True, 'data': CITY_GUIDES[city]}
    
    # 尝试模糊匹配
    for city_name, guide in CITY_GUIDES.items():
        if city in city_name or city_name in city:
            return {'success': True, 'data': guide}
    
    return {'success': False, 'message': f'暂无{city}的详细攻略，我来帮你搜索相关信息吧！'}

def get_current_time():
    """获取当前实际日期和时间"""
    now = datetime.now()
    weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
    return {
        'success': True,
        'data': {
            'datetime': now.strftime('%Y年%m月%d日 %H:%M'),
            'weekday': weekday_names[now.weekday()],
            'date': now.strftime('%Y年%m月%d日'),
            'time': now.strftime('%H:%M'),
            'timestamp': int(now.timestamp())
        }
    }

# 工具映射
TOOL_FUNCTIONS = {
    'web_search': web_search,
    'search_attractions': search_attractions,
    'search_restaurants': search_restaurants,
    'search_hotels': search_hotels,
    'get_weather': get_weather,
    'get_directions': get_directions,
    'address_to_coordinates': address_to_coordinates,
    'get_city_guide': get_city_guide,
    'get_current_time': get_current_time
}

@app.route('/')
def index():
    return send_from_directory('public', 'index.html')

@app.route('/api/agents', methods=['GET'])
def get_agents():
    """获取所有角色"""
    return jsonify({'agents': AGENTS})

@app.route('/api/cities', methods=['GET'])
def get_cities():
    """获取支持的城市"""
    return jsonify({'cities': list(CITY_GUIDES.keys())})

@app.route('/api/city_guide/<city>', methods=['GET'])
def city_guide(city):
    """获取特定城市的攻略"""
    return jsonify(get_city_guide(city))

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    messages = data.get('messages', [])
    agent_type = data.get('agent', 'guide')
    stream = data.get('stream', True)

    if not messages:
        return jsonify({'error': '无效的消息格式'}), 400

    # 获取角色设定
    agent = AGENTS.get(agent_type, AGENTS['guide'])
    
    def generate():
        try:
            # 获取当前时间
            now = datetime.now()
            current_time_str = now.strftime('%Y年%m月%d日 %H:%M')
            weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
            weekday = weekday_names[now.weekday()]
            
            # 构建系统提示词
            system_prompt = f"""{agent['prompt']}

当前你是{agent['name']}。

【重要 - 必须使用以下时间】
当前真实时间：{current_time_str}，{weekday}

【强制要求】
1. 你必须使用上面提供的真实时间，绝对不要编造或推测日期
2. 如果提到"今天"，就是指 {current_time_str}
3. 如果提到"明天"，就是指 {(now + timedelta(days=1)).strftime('%Y年%m月%d日')}
4. 如果提到"后天"，就是指 {(now + timedelta(days=2)).strftime('%Y年%m月%d日')}
5. 根据当前时间给出合适的推荐（如早上推荐早餐、下午推荐下午茶、晚上推荐夜景餐厅）

你可以使用以下工具来获取真实数据：
- web_search: 联网搜索最新资讯、新闻、实时信息（当需要最新信息时必须调用）
- get_current_time: 获取当前实际日期和时间（当需要知道现在几点、今天日期时必须调用此工具）
- search_attractions: 搜索景点、酒店
- search_restaurants: 搜索餐厅
- search_hotels: 搜索酒店
- get_weather: 查询天气
- get_city_guide: 获取城市攻略
- address_to_coordinates: 地址定位
- get_directions: 路线规划

【重要】当你需要知道当前时间、今天日期时，必须调用 get_current_time 工具获取真实时间，不要凭感觉回答。
【重要】当你需要最新信息、新闻、或者高德地图没有的数据时，必须调用 web_search 联网搜索。

请结合真实数据、当前时间和你的人物设定，为用户提供个性化的旅游建议。
你的回复应该：
1. 真诚、有温度，像朋友间的建议
2. 包含具体的地点、地址、推荐理由
3. 根据用户选择的角色提供不同视角的推荐
4. 只使用纯文字和中文标点符号，绝对不要出现任何emoji、颜文字、特殊符号或图形字符
"""

            request_messages = [{'role': 'system', 'content': system_prompt}] + messages

            request_payload = {
                'model': MODEL_NAME,
                'messages': request_messages,
                'stream': True,
                'tools': TOOLS
            }

            response = requests.post(
                f'{BASE_URL}/chat/completions',
                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
                json=request_payload,
                stream=True,
                timeout=180
            )

            if response.status_code != 200:
                yield f"data: {json.dumps({'error': f'API错误: {response.status_code}'})}\n\n"
                return

            full_content = ''
            tool_calls = []

            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str != '[DONE]':
                            try:
                                parsed = json.loads(data_str)
                                delta = parsed.get('choices', [{}])[0].get('delta', {})
                                
                                if 'tool_calls' in delta:
                                    for tc in delta['tool_calls']:
                                        while len(tool_calls) <= tc.get('index', 0):
                                            tool_calls.append({'id': '', 'function': {'name': '', 'arguments': ''}})
                                        if tc.get('id'):
                                            tool_calls[tc['index']]['id'] = tc['id']
                                        if tc.get('function', {}).get('name'):
                                            tool_calls[tc['index']]['function']['name'] = tc['function']['name']
                                        if tc.get('function', {}).get('arguments'):
                                            tool_calls[tc['index']]['function']['arguments'] += tc['function']['arguments']
                                
                                if delta.get('content'):
                                    full_content += delta.get('content', '')
                                    
                            except json.JSONDecodeError:
                                pass

            # 处理工具调用
            if tool_calls:
                tool_results = []
                for tc in tool_calls:
                    func_name = tc['function']['name']
                    try:
                        args = json.loads(tc['function']['arguments']) if tc['function']['arguments'] else {}
                    except:
                        args = {}
                    
                    if func_name in TOOL_FUNCTIONS:
                        result = TOOL_FUNCTIONS[func_name](**args)
                        tool_results.append({
                            'tool_call_id': tc['id'],
                            'role': 'tool',
                            'name': func_name,
                            'content': json.dumps(result, ensure_ascii=False)
                        })

                if tool_results:
                    yield f"data: {json.dumps({'type': 'tool_result', 'tools': tool_results, 'content': full_content})}\n\n"

                # 继续对话获取最终回复
                new_messages = messages + [{'role': 'assistant', 'content': full_content, 'tool_calls': tool_calls}] + tool_results
                
                final_payload = {
                    'model': MODEL_NAME,
                    'messages': [{'role': 'system', 'content': system_prompt}] + new_messages,
                    'stream': True
                }

                full_content = ''
                final_response = requests.post(
                    f'{BASE_URL}/chat/completions',
                    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
                    json=final_payload,
                    stream=True,
                    timeout=180
                )

                for line in final_response.iter_lines():
                    if line:
                        line = line.decode('utf-8')
                        if line.startswith('data: '):
                            data_str = line[6:]
                            if data_str != '[DONE]':
                                try:
                                    parsed = json.loads(data_str)
                                    if parsed.get('choices', [{}])[0].get('delta', {}).get('content'):
                                        content = parsed['choices'][0]['delta']['content']
                                        full_content += content
                                        yield f"data: {json.dumps({'content': content, 'partial': True})}\n\n"
                                except:
                                    pass
                            else:
                                yield f"data: {json.dumps({'content': full_content, 'type': 'done'})}\n\n"
                return

            # 无工具调用
            if full_content:
                yield f"data: {json.dumps({'content': full_content, 'type': 'done'})}\n\n"

            yield "data: [DONE]\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return Response(generate(), mimetype='text/event-stream')

@app.route('/api/models', methods=['GET'])
def get_models():
    return jsonify({'model': MODEL_NAME, 'gaodeConfigured': bool(GAODE_API_KEY)})

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@app.route('/api/time', methods=['GET'])
def get_time():
    """直接获取当前实际时间"""
    return jsonify(get_current_time())

@app.route('/api/weather', methods=['GET'])
def weather():
    """直接获取天气API"""
    city = request.args.get('city', '')
    if not city:
        return jsonify({'success': False, 'message': '请提供城市名称'})
    return jsonify(get_weather(city))

if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════╗
║     AI 智能旅游规划系统 (多角色Agent版)                      ║
╠══════════════════════════════════════════════════════════════╣
║  服务地址: http://localhost:5000                               ║
║  模型: {model:<50}║
║  高德API: {gaode:<47}║
╠══════════════════════════════════════════════════════════════╣
║  支持的角色:                                                  ║
║  [本地人] [美食博主] [学生党] [情侣游] [家庭游] [导游]        ║
╠══════════════════════════════════════════════════════════════╣
║  支持的城市:                                                  ║
║  杭州 | 上海 | 北京 | 成都 | 西安 | 重庆 | 广州 | 深圳 ...     ║
╚══════════════════════════════════════════════════════════════╝
    """.format(model=MODEL_NAME, gaode='已配置' if GAODE_API_KEY else '未配置'))
    app.run(host='0.0.0.0', port=5000, debug=False)
