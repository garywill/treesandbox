# heads.py里只能放常量，不能放变量
# 这个文件用 from heads import * 导入 ， 只会被实际执行一次


import os, sys, shutil, subprocess, pwd, grp, time, pty, ctypes, ctypes.util, atexit, json, copy, tempfile, struct, re, socket, signal, asyncio, datetime , types, select, fcntl, traceback, random , errno, shlex, enum, argparse, hashlib, io, resource, string, platform, zipfile, termios
from pathlib import Path
from glob import glob
shutil.rmtree = None

# 多少秒认为所有subp应该启动了，如果没有则认为启动失败，退出沙箱
# 1- 非xpra  2-xpra
T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_1 = 10
T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_2 = 60

# pidns leader 的daemon的循环间隔
PERIOD_PIDNSLEADER_LOOP = 0.2
# outest daemon的循环间隔
PERIOD_OUTEST_LOOP = 0.2

# 剪贴板操作超时时间
TOUT_CLIPBD = 0.5
# 剪贴板任务间隔（ NOTE 间隔要够大，比其超时时间大）
T_CLIPBD_ITV = 1.5

