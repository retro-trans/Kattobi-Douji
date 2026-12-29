"""Boot the newest build and save test states: e_title, e_mapnow (first map screen), e_lineup.
Run after every build: savestates keep the old build's resident code in RAM."""
import os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import play
D = max(glob.glob(os.path.join(play.ROOT, 'work', 'output', '*English*.fds')), key=os.path.getmtime)
play.run(['w1100'], disk=D, save='e_title')
play.run('poke:A86D:04 a w30 a w600 a w700 a w200 save:e_mapnow a w250 a w200 a w250 a w300 a w1200 s:st_lineup'.split(), disk=D, load='e_title', save='e_lineup')
