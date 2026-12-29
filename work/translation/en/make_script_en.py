import json
S={
0:"Oshino!",1:"Okido!",2:"Saijo!",3:"Taki!",4:"Emi!",5:"Tetsumaru! Daigoro!",
6:"Producer\n{in}Junichi Nagai",7:"Director\n{in}Shigeru Morita",8:"Game Design\n{in}Shinichi Hayashi\n{in}Yokohama Carp",9:"Programming\n{in}Musical Arts",
0xA:"Lag Pitch 1",0xB:"Lead Ball",0xC:"Called Shot",0xD:"Whirl Swing",0xE:"Shape-Shift",0xF:"Lag Swing 1",
0x10:"Graphics\n{in}Koji Isoda",0x11:"Music\n{in}Nobuyuki Nakamura\n{in}Hajime Ohara",0x12:"Promotion\n{in}Yuko Kieda",0x13:"Gamer\n{in}Takuya Suzuki",
0x14:"{in}Play a game?\n{in}Yes\n{in}No{choice}",0x15:"{in}Fight which clan?\n{in}Shield Clan\n{in}Sword Clan{choice}",
0x16:"Won't you join my team?",
0x17:"Play a game against us. If you win, you've got a deal.",
0x18:"Heh heh heh... Come back any time. I'll take you on.",
0x19:"A promise is a promise. I'll join your team.",
0x1A:"You can use that from now on!",
0x1B:"Will you play a game against us?",
0x1C:"Very well... I'll fight you!",
0x1D:"Production & Copyright\n{in}Pack-In-Video",
0x1E:"I'm Douji Sarutobi, a ninja training in the way of baseball. Nice to meet you!{page}Let me introduce my best friend, Akio Maru.",
0x1F:"Heh heh heh... Nice to meet you!{page}Hey, Douji, a letter just came by carrier pigeon. Let's open it.",
0x20:"It's a letter from Gramps! Let's see here...",
0x21:"Douji, something terrible has happened. Villains have stolen our secret ninja scroll!{page}What's more, they've taken me prisoner! Come and save me, Douji...{page}But they are strong. You cannot beat them alone. First, you must gather teammates.",
0x22:"This is terrible! Let's go, Akio!",
0x23:"First, we've gotta round up some teammates. Let's go try the nearby junior high.",
0x24:"Use it when you're pitching, and you can play your card after the other side does.",
0x25:"Use it when you're pitching, and you can dodge the batter's power.{page}Also, not to brag, but I can speak English.",
0x26:"Then let me do the talking for you.",
0x27:"Use it when I'm at bat, and all I have to do is make contact for a home run.{page}If you want to play Shiratori Academy, I'll try talking to them.",
0x28:"Then I'll teach you how to throw the Flame Ball.{page}Use it when you're pitching, and you can burn up to 3 of the other side's cards.",
0x29:"? ? ?",0x2A:"Okay! Let's play ball.",
0x2B:"That's a ninja for you! I can't join your team, but I'll teach you the Whirl Swing.{page}Use it when you're batting, and you can turn the other side's cards face up.",
0x2C:"Me, join up with a shrimpy little monkey like you? No way!!!",
0x2D:"Eek! It's Taki! In that case, I suppose we could play you.",
0x2E:"Tee hee... We'll play you again any time.",
0x2F:"A promise is a promise. I'll join your team.{page}You can use Shape-Shift from now on.{page}It works for pitching and batting, and lets you swap out just 2 of your cards.",
0x30:"Next up is Enma Academy, home of Tetsumaru and Daigoro.",
0x31:"Now, now. This genius is asking you, too.",
0x32:"You can use the Whirl Pitch from now on!{page}Use it when you're pitching, and you can turn the other side's cards face up.{page}Now, your next opponents are the Shield Clan and Sword Clan of Hida-Takayama.",
0x33:"You're good... Then I'll give you the shield passed down in our clan, and Lag Pitch 2.{page}It lasts longer than Lag Pitch 1.",
0x34:"Hm! So you have both the sword and shield...{page}Then go fight your true enemy, the Shadow Clan!",
0x35:"You're good... Then I'll give you the sword passed down in our clan, and Lag Swing 2.{page}It lasts longer than Lag Swing 1.",
0x36:"We're finally here, Shadow Clan!",
0x37:"So you came, brat. I'm impressed the likes of you won your way here.",
0x38:"Give back Gramps and the scroll!",
0x39:"If you can beat us in a game!",
0x3A:"Ha ha ha... Let this be a lesson to you, and give up.",
0x3B:"Grr... We lost. We have no choice. Take the old man and the scroll, and go.",
0x3C:"Splendid, Douji! To think you've grown this much...{page}But you didn't do it alone. It's because everyone worked together.{page}Friends truly are worth having.",
0x3D:"Yep! It's all thanks to the power of friendship!",
0x3E:"Use it when you're batting, and you can play your card after the other side does.",
}
NEXT={0,1,2,3,4,5,0xA,0xB,0xC,0xD,0xE,0xF}
o={}
for i in range(0x3F): o['story_%02X'%i]=S[i]+('{next}' if i in NEXT else '')
T="Aozora|Fifth JH|Uemachi JH|Eisai JH|Arashigaoka|American|Shiratori|Enma|Shield Clan|Sword Clan|Shadow Clan".split('|')
for i,t in enumerate(T): o['team_%d'%i]=t
N="""Aoki Kaneda Akio Douji Tamon Narumo Haba Maekawa Yaku
Oguri Hayashi Iida Oshino Momita Kimura Ishikawa Kieda Nagai
Sakai Machida Shibata Okido Yoshiki Karaki Matsumoto Tsukahara Yamashita
Waseda Keio Hosei Saijo Meiji Nihon Tokai Tsukuba Musashi
Wakamatsu Yamamoto Ohsan Taki Tabuchi Kakefu Takagi Kawakami Enatsu
John Paul Bay Hank Mark Eric Tom Smith Henry
Midori Masami Yuka Emi Kumi Shigemi Asuka Kaede Mami
Shishimaru Inukai Tetsumaru Daigoro Washio Takaoka Saruta Nekoyama Kumada
Takamori Yukichi Shinsaku Ryoma Taisuke Koin Izo Kaoru Toshimichi
Hida Iga Shinano Satsuma Tosa Saga Sagami Mikawa Mino
Oda Takeda Toyotomi Ieyasu Kuroda Kenshin Date Akechi Shimazu""".split()
assert len(N)==99
for i,n in enumerate(N): o['name_%02d'%i]=n
for i,s in enumerate("Lag Swing 1|Lag Swing 2|Shape-Shift|Whirl Swing|Called Shot|Lag Pitch 1|Lag Pitch 2|Shape-Shift|Whirl Pitch|Lead Ball|Flame Ball".split('|')): o['skill_%d'%i]=s
for i,s in enumerate("Need more POW|Game over!|Change sides!|Out!|Double play!|Triple play!|Hit by pitch!|Strike!|Ball!|Foul!|Bunt!|Base hit!|A double!|A triple!|Home run!".split('|')): o['match_%02d'%i]=s
o.update(ui_player1="Player1",ui_player2="Player2",ui_listhead="Name POW",ui_top=" Top ",ui_bottom=" Bot ",ui_end="The End",ui_side="Insert side {B} ",ui_save="Save game{?}",ui_yes="{>}Yes  No",ui_no=" Yes {>}No",ui_batting="Batting",ui_pitching="Pitching",
map_eisai="Eisai",map_uemachi="Uemachi",map_american="American School",map_daigo="Fifth JH",map_shiratori="Shiratori",map_arashi="Arashigaoka",map_aozora="Aozora",
gfx_wait="Please wait",gfx_error="Error",gfx_logo="Kattobi! Douji")
json.dump(o,open('work/translation/en/script.en.json','w',encoding='utf-8'),indent=1,ensure_ascii=False)
import sys; sys.path.insert(0,'tools')
from font import *
src={r['id'] for r in json.load(open('work/source/script.json',encoding='utf-8'))}
print('missing',src-set(o),'extra',set(o)-src)
print('names not fitting 32px:',[n for n in N if not fits(n,4)],' not 40px:',[n for n in N if not fits(n,5)])
for k,w in(('map_eisai',4),('map_uemachi',4),('map_american',8),('map_daigo',4),('map_shiratori',4),('map_arashi',7),('map_aozora',4)): print(k,fits(o[k],w),width(o[k],NARROW))
import re; print('story chars',sum(len(re.sub(r'\{\w+\}','.',v)) for k,v in o.items() if k.startswith('story')), sorted(set(re.sub(r'\{\w+\}','',''.join(v for k,v in o.items() if k.startswith('story'))))-set(MAIN)))
