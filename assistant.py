import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import chess, chess.engine, chess.pgn
import io
from pathlib import Path
import numpy as np
from PIL import ImageGrab, Image, ImageTk, ImageDraw
import threading, queue
import sys, ctypes, math
from vision import features, train, classify, square_index, display_index, white_at_bottom, player_turn, calibration_ok
from tracker import Observation, reconcile
from evaluation import evaluation_text
from selection import Selection, crop_screen
from gridfit import fit_grid
from opening import opening_match, opening_candidates
from vision import save_templates, load_templates
from continuity import anchored_costs, adapt_templates
if sys.platform == "win32":
 try:
  if not ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
   ctypes.windll.shcore.SetProcessDpiAwareness(2)
 except Exception:
  try: ctypes.windll.user32.SetProcessDPIAware()
  except Exception: pass

root=tk.Tk(); root.title('Offline Chess Assistant'); root.geometry('450x760'); root.minsize(420,690); root.attributes('-topmost',True)
board=chess.Board(); region=None; templates={}; engine=None; busy=False; running=False; flipped=False; results=queue.Queue(); generation=0; best=None; latest=None; analyzed_fen=None; uncertain_count=0; last_eval=None; engine_error=None
anchor_image=None; anchor_symbols=None
track_results=queue.Queue(); tracking=False; next_capture=0; cache_path=Path(__file__).with_name('piece_templates.npz')
status=tk.StringVar(value='Select Stockfish, then calibrate on the starting position.')
move=tk.StringVar(value='—'); orientation=tk.BooleanVar(value=False); player=tk.StringVar(value="Auto (bottom color)")
preview=tk.Label(root); preview.pack(pady=5)
tk.Label(root,textvariable=move,font=('Segoe UI',26,'bold')).pack()
tk.Label(root,textvariable=status,wraplength=380).pack(pady=5)
eval_text=tk.StringVar(value='Evaluation —')
tk.Label(root,textvariable=eval_text,font=('Segoe UI',12,'bold')).pack()
eval_bar=tk.Canvas(root,width=320,height=22,bg='#252525',highlightthickness=1,highlightbackground='#888888');eval_bar.pack(pady=(2,6))
def set_eval(score=None):
 text,pct=evaluation_text(*score) if score is not None else ('Evaluation —',50)
 eval_text.set(text);eval_bar.delete('all')
 # White portion left, Black portion right, independent of board orientation.
 eval_bar.create_rectangle(0,0,320*pct/100,22,fill='#eeeeee',outline='')
 eval_bar.create_line(160,0,160,22,fill='#888888',dash=(2,2))
set_eval()
def choose_engine():
 global engine,generation,analyzed_fen
 if running or busy:status.set("Stop and wait for analysis before changing engine.");return
 p=filedialog.askopenfilename(filetypes=[('Stockfish executable','*.exe'),('All files','*.*')])
 if not p:return
 try:
  if engine:
   try:engine.quit()
   except Exception:pass
  engine=chess.engine.SimpleEngine.popen_uci(p,timeout=10); generation+=1; analyzed_fen=None; status.set('Stockfish ready.')
 except Exception as e:messagebox.showerror('Engine error',str(e))
def desktop():
 if sys.platform=='win32':
  u=ctypes.windll.user32
  origin=(u.GetSystemMetrics(76),u.GetSystemMetrics(77))
  im=ImageGrab.grab(all_screens=True).convert('RGB')
  if im.size!=(u.GetSystemMetrics(78),u.GetSystemMetrics(79)):
   raise RuntimeError('Windows display geometry does not match the screenshot. Restart the application after changing display settings.')
  return im,origin
 return ImageGrab.grab().convert('RGB'),(0,0)
def capture():
 im,origin=desktop()
 return crop_screen(im,origin,region)
def render(im,m=None):
 thumb=im.resize((320,320)).convert('RGBA')
 if m:
  layer=Image.new('RGBA',thumb.size); d=ImageDraw.Draw(layer)
  points=[]
  for sq in (m.from_square,m.to_square):
   i=next(i for i in range(64) if square(i)==sq); x=(i%8)*40;y=(i//8)*40
   d.rectangle((x+1,y+1,x+38,y+38),fill=(20,220,70,95),outline=(0,160,40,255),width=3);points.append((x+20,y+20))
  import math
  a,b=points; angle=math.atan2(b[1]-a[1],b[0]-a[0]);d.line([a,b],fill=(0,155,40,240),width=6)
  d.polygon([b,(b[0]-14*math.cos(angle-.5),b[1]-14*math.sin(angle-.5)),(b[0]-14*math.cos(angle+.5),b[1]-14*math.sin(angle+.5))],fill=(0,155,40,255))
  thumb=Image.alpha_composite(thumb,layer)
 photo=ImageTk.PhotoImage(thumb);preview.configure(image=photo);preview.image=photo
def my_color():return ("Black" if flipped else "White") if player.get().startswith("Auto") else player.get()
def square(i):return square_index(i,flipped)
def expected(b):
 pieces={sq:p.symbol() for sq,p in b.piece_map().items()}
 return [pieces.get(square(i),'.') for i in range(64)]
def select_board(reuse=False):
 global running,generation,best,analyzed_fen,anchor_image,anchor_symbols
 anchor_image=anchor_symbols=None
 if reuse and not templates:
  status.set('Calibrate on the starting position first.');return
 running=False;generation+=1;best=None;analyzed_fen=None;hide_hint();move.set('—');set_eval();root.withdraw();root.after(400,lambda: overlay(reuse))
def overlay(reuse=False):
 try: snap,origin=desktop()
 except Exception as e:
  root.deiconify();messagebox.showerror('Screenshot error',str(e));return
 win=tk.Toplevel(root);win.title('Select board on this screenshot — Esc to cancel');win.attributes('-topmost',True)
 sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
 scale=min((sw-80)/snap.width,(sh-160)/snap.height,1)
 dw,dh=max(1,round(snap.width*scale)),max(1,round(snap.height*scale))
 mapping=Selection(snap.width,snap.height,dw,dh,*origin)
 msg=tk.StringVar(value='Drag from the top-left to bottom-right of the 8 × 8 board, including all squares. Narrow wooden frames are removed automatically. Then confirm.')
 tk.Label(win,textvariable=msg,wraplength=max(300,dw)).pack(pady=5)
 cv=tk.Canvas(win,width=dw,height=dh,highlightthickness=0,cursor='cross');cv.pack()
 photo=ImageTk.PhotoImage(snap.resize((dw,dh),Image.Resampling.LANCZOS));cv.image=photo;cv.create_image(0,0,anchor='nw',image=photo)
 start=[];rect=[];candidate=[]
 def down(e):
  start[:]=[e.x,e.y];candidate.clear();confirm.configure(state='disabled')
  if rect:cv.delete(rect[0])
  rect[:]=[cv.create_rectangle(e.x,e.y,e.x,e.y,outline='#ffff00',width=3)]
 def drag(e):
  if rect:cv.coords(rect[0],*start,e.x,e.y)
 def up(e):
  if not start:return
  drag(e)
  try:
   candidate[:]=[mapping.box(start,(e.x,e.y))];a,b,c,d=candidate[0]
   msg.set(f'Selected {c-a} × {d-b} pixels. Confirm if the yellow outline matches the entire board.')
   confirm.configure(state='normal')
  except ValueError as ex:msg.set(str(ex))
 def accept():
  global region
  if not candidate:return
  region=candidate[0];win.destroy()
  # Refine the selected screenshot to the actual 8x8 grid, and keep the
  # same refined physical coordinates for future captures and the overlay.
  im=crop_screen(snap,origin,region)
  a,b,c,d=fit_grid(im); x,y=region[:2]; region=(x+a,y+b,x+c,y+d); im=im.crop((a,b,c,d))
  if reuse:
   root.deiconify();render(im);status.set('Board relocated. Resuming with saved templates.');start()
  else:calibrate(im)
 def cancel(e=None):win.destroy();root.deiconify();status.set('Selection cancelled.');
 cv.bind('<ButtonPress-1>',down);cv.bind('<B1-Motion>',drag);cv.bind('<ButtonRelease-1>',up);win.bind('<Escape>',cancel);win.protocol('WM_DELETE_WINDOW',cancel)
 controls=tk.Frame(win);controls.pack(pady=5)
 confirm=tk.Button(controls,text='Confirm board selection',command=accept,state='disabled');confirm.pack(side='left',padx=5)
 tk.Button(controls,text='Cancel',command=cancel).pack(side='left',padx=5)
def calibrate(im):
 global board,templates,flipped,generation,running,best,analyzed_fen,uncertain_count,anchor_image,anchor_symbols
 if not region or min(region[2]-region[0],region[3]-region[1])<80:root.deiconify();return
 render(im); generation+=1; running=False
 flipped=not white_at_bottom(im); orientation.set(flipped)
 candidates=list(opening_candidates(chess.Board(),2))
 found=opening_match(im,candidates,expected)
 if found is None:
  root.deiconify();status.set('Verify the current position to calibrate without restarting.');edit_position(im, calibrating=True);return
 fresh=train(im,expected(found))
 if len(fresh)!=13:
  root.deiconify();edit_position(im,calibrating=True);return
 board=found;templates=fresh;anchor_image=im.copy();anchor_symbols=expected(board);best=None;analyzed_fen=None;uncertain_count=0;set_eval();root.deiconify()
 try:save_templates(cache_path,templates,flipped)
 except OSError:pass
 move.set('—');status.set('Calibrated: '+('Black' if flipped else 'White')+' at bottom. '+str(len(board.move_stack))+' opening half-moves already played.')
 if engine:start()

def reuse_saved():
 global templates,flipped
 try:
  templates,flipped=load_templates(cache_path);orientation.set(flipped);select_board(True)
 except Exception as e:status.set('No usable saved calibration: '+str(e))

def flip_orientation():
 global flipped,generation,best,analyzed_fen,anchor_image,anchor_symbols
 anchor_image=anchor_symbols=None
 flipped=not flipped;orientation.set(flipped);generation+=1;best=None;analyzed_fen=None;hide_hint();move.set('—');set_eval()
 if templates:
  try:save_templates(cache_path,templates,flipped)
  except OSError:pass
def analyze(b,g,eng):
 try:
  info=eng.analyse(b,chess.engine.Limit(time=0.65)); pv=info.get('pv',[]); m=pv[0] if pv else None
  white=info['score'].white(); score=(white.score(),white.mate())
  results.put((g,b.fen(),b.san(m)+'  ('+m.uci()+')' if m else 'No move',m,score,None))
 except Exception as e:results.put((g,b.fen(),'—',None,None,str(e)))
def start():
 global running,best,analyzed_fen,generation
 if not engine or not templates:status.set('Select Stockfish and calibrate first.');return
 generation+=1; running=True; best=None; analyzed_fen=None; set_eval(); move.set('—'); status.set('Watching board…')
def stop():
 global running,generation,best,analyzed_fen
 running=False;generation+=1;best=None;analyzed_fen=None;status.set('Stopped.');move.set('—');set_eval();hide_hint()
hint=None
hint_enabled=tk.BooleanVar(value=True)
def hide_hint():
 if hint is not None:hint.withdraw()
def show_hint(m):
 global hint
 if not m or not hint_enabled.get() or sys.platform!='win32':hide_hint();return
 if hint is None:
  hint=tk.Toplevel(root);hint.withdraw();hint.overrideredirect(True);hint.attributes('-topmost',True);hint.attributes('-transparentcolor','#ff00ff')
  hint.cv=tk.Canvas(hint,bg='#ff00ff',highlightthickness=0);hint.cv.pack(fill='both',expand=True)
 x,y,x2,y2=region;w=x2-x;h=y2-y
 hint.geometry(f'{w}x{h}{x:+d}{y:+d}');cv=hint.cv;cv.delete('all');pts=[]
 for sq in (m.from_square,m.to_square):
  i=display_index(sq,flipped);a=i%8*w/8;b=i//8*h/8
  cv.create_rectangle(a+3,b+3,a+w/8-3,b+h/8-3,outline='#00e050',width=4);pts.extend([a+w/16,b+h/16])
 cv.create_line(*pts,fill='#00d050',width=7,arrow=tk.LAST,arrowshape=(18,22,8))
 hint.deiconify();hint.update_idletasks()
 hwnd=ctypes.windll.user32.GetParent(hint.winfo_id()) or hint.winfo_id()
 style=ctypes.windll.user32.GetWindowLongW(hwnd,-20)
 ctypes.windll.user32.SetWindowLongW(hwnd,-20,style|0x20|0x80000|0x08000000|0x80)
 ctypes.windll.user32.SetWindowPos(hwnd,-1,x,y,w,h,0x10)
def prepare_tick():
 hide_hint();root.after(90,tick)
def reset_position(b):
 global board,generation,best,analyzed_fen,uncertain_count,anchor_image,anchor_symbols
 anchor_image=anchor_symbols=None
 board=b;generation+=1;best=None;analyzed_fen=None;uncertain_count=0;set_eval();move.set('—');hide_hint()
 status.set('Position restored.');
 if engine and templates and region is not None:start()
def recover_screen():
 stop()
 if region is None:status.set('Select the board first.');return
 try:edit_position(capture(),calibrating=not bool(templates))
 except Exception as e:messagebox.showerror('Recovery failed',str(e))

def edit_position(im,calibrating=False):
 """Explicit visual confirmation: screenshot alone cannot recover history."""
 global templates,anchor_image,anchor_symbols
 win=tk.Toplevel(root);win.title('Verify board and resume');win.attributes('-topmost',True);win.grab_set()
 if templates and not calibrating:
  labels,costs=classify(im,templates); symbols=[labels[i] for i in costs.argmin(axis=1)]
 else:
  symbols=expected(chess.Board())
 turn=tk.StringVar(value='Choose turn'); palette=tk.StringVar(value='.')
 # Castling rights are unknown after a gap; require explicit selection.
 rights={p:tk.BooleanVar(value=False) for p in 'KQkq'}
 ep=tk.StringVar(value='-'); full=tk.StringVar(value=str(max(1,board.fullmove_number)))
 glyph=dict(zip('PNBRQKpnbrqk.','♙♘♗♖♕♔♟♞♝♜♛♚·'))
 tk.Label(win,text='Compare the screenshot (left) with the editable board (right). Select a piece below, then click any incorrect square.',wraplength=650).pack(pady=5)
 frame=tk.Frame(win);frame.pack();photo=ImageTk.PhotoImage(im.resize((320,320))); lab=tk.Label(frame,image=photo);lab.image=photo;lab.grid(row=0,column=0,padx=5)
 grid=tk.Frame(frame);grid.grid(row=0,column=1,padx=5); cells=[]
 def redraw():
  for i,b in enumerate(cells):b.configure(text=glyph[symbols[i]],fg='#222222' if symbols[i].islower() else '#ffffff',bg='#779556' if (i//8+i%8)%2 else '#c3b994')
 def paint(i):symbols[i]=palette.get();redraw()
 for i in range(64):
  b=tk.Button(grid,width=2,height=1,font=('Segoe UI Symbol',19),command=lambda i=i:paint(i));b.grid(row=i//8,column=i%8);cells.append(b)
 redraw()
 pal=tk.Frame(win);pal.pack(pady=5)
 for p in '.PNBRQKpnbrqk':tk.Radiobutton(pal,text=glyph[p],variable=palette,value=p,indicatoron=False,font=('Segoe UI Symbol',18),width=2).pack(side='left')
 def initial():symbols[:]=expected(chess.Board());redraw()
 def clear():symbols[:]=['.']*64;redraw()
 def flip():
  global flipped
  flipped=not flipped;orientation.set(flipped);redraw();orient.set('Black at bottom' if flipped else 'White at bottom')
 orient=tk.StringVar(value='Black at bottom' if flipped else 'White at bottom')
 opts=tk.Frame(win);opts.pack();tk.Button(opts,text='Starting pieces',command=initial).pack(side='left');tk.Button(opts,text='Clear',command=clear).pack(side='left');tk.Button(opts,text='Switch orientation',command=flip).pack(side='left');tk.Label(opts,textvariable=orient).pack(side='left')
 row=tk.Frame(win);row.pack(pady=5);tk.Label(row,text='Actual side to move:').pack(side='left');tk.OptionMenu(row,turn,'Choose turn','White','Black').pack(side='left')
 row=tk.Frame(win);row.pack();tk.Label(row,text='Castling rights (tick only if known):').pack(side='left')
 for p in 'KQkq':tk.Checkbutton(row,text=p,variable=rights[p]).pack(side='left')
 row=tk.Frame(win);row.pack();tk.Label(row,text='En passant target (- if none):').pack(side='left');tk.Entry(row,textvariable=ep,width=5).pack(side='left');tk.Label(row,text='Move:').pack(side='left');tk.Entry(row,textvariable=full,width=5).pack(side='left')
 tk.Label(win,text='Unknown castling/en passant rights are not inferred. Repetition and half-move history reset; use PGN for full history or FEN for exact current state.',wraplength=650).pack(pady=5)
 def accept():
  global templates,anchor_image,anchor_symbols
  try:
   if turn.get() not in ('White','Black'):raise ValueError('Choose the actual side to move.')
   b=chess.Board(None)
   for i,p in enumerate(symbols):
    if p!='.':b.set_piece_at(square(i),chess.Piece.from_symbol(p))
   fen=f"{b.board_fen()} {'w' if turn.get()=='White' else 'b'} {''.join(p for p in 'KQkq' if rights[p].get()) or '-'} {ep.get().strip()} 0 {int(full.get())}"
   b=chess.Board(fen)
   if not b.is_valid():raise ValueError('Position is not legal. Check the pieces, orientation, turn and castling fields.')
   if not messagebox.askyesno('Confirm exact position','Have you checked every square and the actual side to move?',parent=win):return
   fresh=train(im,symbols)
   if calibrating:templates=fresh
   else:templates={**templates,**fresh}
   save_templates(cache_path,templates,flipped)
   win.destroy();reset_position(b);anchor_image=im.copy();anchor_symbols=expected(b)
  except Exception as e:messagebox.showerror('Cannot resume',str(e),parent=win)
 tk.Button(win,text='Confirm position and resume',command=accept).pack(pady=6)
 tk.Button(win,text='Cancel',command=win.destroy).pack(pady=3)
def paste_fen():
 stop()
 fen=simpledialog.askstring('Exact position','Paste the current FEN (including side to move and castling rights).',parent=root)
 if not fen:return
 try:
  b=chess.Board(fen)
  if not b.is_valid():raise ValueError('Invalid chess position.')
  reset_position(b)
 except Exception as e:messagebox.showerror('Invalid FEN',str(e))
def paste_pgn():
 stop()
 try:pgn=root.clipboard_get()
 except tk.TclError:pgn=''
 if not pgn or not messagebox.askyesno('Restore game','Import the PGN or move list currently on your clipboard?'):
  pgn=simpledialog.askstring('Restore game','Paste the complete PGN or SAN move list, starting from the initial position:',parent=root)
 if not pgn:return
 try:
  game=chess.pgn.read_game(io.StringIO(pgn))
  if game is None or game.errors:raise ValueError('PGN could not be parsed completely.')
  b=game.end().board()
  if not b.is_valid() or not list(game.mainline_moves()):raise ValueError('No valid moves found.')
  reset_position(b)
 except Exception as e:messagebox.showerror('Invalid PGN',str(e))

def track_frame(im,b,g,flip,t,previous,previous_symbols):
 try:
  labels,costs,stable=anchored_costs(im,t,previous,previous_symbols);obs=Observation(labels,costs)
  def exp(pos):
   pieces={sq:p.symbol() for sq,p in pos.piece_map().items()}
   return [pieces.get(square_index(i,flip),'.') for i in range(64)]
  matched,reason=reconcile(b,obs,exp)
  updated=adapt_templates(t,im,exp(matched)) if matched is not None and matched.fen()!=b.fen() else t
  track_results.put((g,im,matched,reason,None,updated))
 except Exception as e:track_results.put((g,im,None,'Recognition error',str(e),t))

def capture_async(g):
 global tracking,latest
 if not running or g!=generation:
  tracking=False;return
 try:
  im=capture();latest=im
  threading.Thread(target=track_frame,args=(im,board.copy(),g,flipped,templates,anchor_image,anchor_symbols),daemon=True).start()
 except Exception as e:
  tracking=False;status.set('Capture error: '+str(e));move.set('—');set_eval();hide_hint()

def tick():
 global board,busy,best,latest,analyzed_fen,uncertain_count,last_eval,engine_error,tracking,next_capture,anchor_image,anchor_symbols,templates
 import time
 while not results.empty():
  g,fen,s,m,score,error=results.get();busy=False
  if running and g==generation and fen==board.fen():
   if error:engine_error=error;analyzed_fen=None;best=None
   elif m is None or m in board.legal_moves:
    analyzed_fen=fen;last_eval=score;best=m;engine_error=None
 while not track_results.empty():
  g,im,matched,reason,error,updated=track_results.get();tracking=False
  if not running or g!=generation:continue
  if matched is None:
   uncertain_count+=1;status.set((error or reason)+f' ({uncertain_count}). Click Verify / reconnect to correct the board.');move.set('—');set_eval();render(im);hide_hint()
   if uncertain_count>=4:
    status.set('Still retrying. Click Verify / reconnect to restore this position without restarting.')
  else:
   uncertain_count=0;templates=updated
   if anchor_image is None or matched.fen()!=board.fen():anchor_image=im.copy();anchor_symbols=expected(matched)
   if matched.fen()!=board.fen():board=matched;best=None;analyzed_fen=None;last_eval=None
   status.set(('White' if board.turn else 'Black')+' to move | You: '+my_color()+' | Move '+str(board.fullmove_number)+' | '+reason)
   own=player_turn(board.turn,my_color());valid=analyzed_fen==board.fen()
   if board.is_game_over():move.set(board.result());set_eval();shown=None
   else:
    set_eval(last_eval if valid else None)
    shown=best if own and valid and best in board.legal_moves else None
    move.set(board.san(shown)+'  ('+shown.uci()+')' if shown else (('Engine error: '+engine_error) if engine_error else ('Analyzing…' if own else 'Waiting for opponent')))
    if not busy and not valid:
     busy=True;threading.Thread(target=analyze,args=(board.copy(),generation,engine),daemon=True).start()
   render(im,shown);show_hint(shown)
 if running and not tracking and time.monotonic()>=next_capture:
  tracking=True;next_capture=time.monotonic()+.65;hide_hint();root.after(90,lambda g=generation:capture_async(g))
 root.after(100,tick)
tk.Label(root,text='My playing color (independent of board orientation)').pack()
tk.OptionMenu(root,player,'Auto (bottom color)','White','Black').pack()
tk.Checkbutton(root,text='Detected orientation: Black at bottom',variable=orientation,state='disabled').pack()
tk.Checkbutton(root,text='Show arrow directly over chessboard',variable=hint_enabled).pack()
controls=tk.Frame(root);controls.pack(pady=3,fill='x',padx=7)
buttons=[('Select Stockfish EXE',choose_engine),('Select board / calibrate',select_board),('Start / resume',start),('Stop',stop),('Relocate board',lambda:select_board(True)),('Load saved calibration',reuse_saved),('Flip board orientation',flip_orientation),('Verify / reconnect',recover_screen),('Paste exact FEN',paste_fen),('Restore game from PGN',paste_pgn)]
for i,(label,fn) in enumerate(buttons):tk.Button(controls,text=label,command=fn).grid(row=i//2,column=i%2,sticky='ew',padx=3,pady=2)
for i in range(2):controls.columnconfigure(i,weight=1)

def close():
 stop()
 if engine is not None and not busy:
  try:engine.quit()
  except Exception:pass
 root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
root.after(100,tick);root.mainloop()
