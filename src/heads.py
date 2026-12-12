# heads.py里只能放常量，不能放变量
# 这个文件用 from heads import * 导入 ， 只会被实际执行一次


import os, sys, shutil, subprocess, pwd, grp, time, pty, ctypes, ctypes.util, atexit, json, copy, tempfile, struct, re, socket, signal, asyncio, datetime , types, select, fcntl, traceback, random , errno, shlex, enum, argparse, hashlib, io, resource, string, platform, zipfile, termios
from pathlib import Path
from glob import glob
shutil.rmtree = None


# 层配置和cmpnn进程条目的start_after的默认等待socket被监听的时间
T_DFT_WAIT_STARTAFTER_SOCKET = 6

# 多少秒认为所有subp应该启动了，如果没有则认为启动失败，退出沙箱
# 1- 非xpra  2-xpra
T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_1 = 10
T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_2 = 60

# 等待XpraServer的socket最多等待多久
T_WAIT_XPRASERVER_SOCKET = 40

# pidns leader 的daemon的循环间隔
PERIOD_PIDNSLEADER_LOOP = 0.2
# outest daemon的循环间隔
PERIOD_OUTEST_LOOP = 0.2
# outest空闲时更新alive进程列表的时间间隔
T_ITV_IDLE_UPDATE_ALIVE_PROCS = 2

# 子层产生subp后，等待最外层拿到subp的pidfd的超时时间
TOUT_WAIT_PIDFD = 5

# 剪贴板操作超时时间
TOUT_CLIPBD = 0.5
# 剪贴板任务间隔（ NOTE 间隔要够大，比其超时时间大）
T_CLIPBD_ITV = 1.5


# 最外层退出清理时，给多少时间等待子进程正常退出
TOUT_OUTEST_CLEANUP_CHILDREN_EXIT = 5
# PIDNSLEADER 退出清理时，给多少秒（必须是整数）等待子进程正常退出
TOUT_PIDNSLEADER_CLEANUP_CHILDREN_EXIT = 3


# 探测可能的要复用的实例时，允许多长时间让一个正在启动的旧实例创建 OServ.socket
T_RUNNING_INSTANCE_BOOT_1 = 1.5
# 探测可能的要复用的实例时，允许多长时间让一个正在启动的旧实例开始监听它自己的OServ.socket
T_RUNNING_INSTANCE_BOOT_2 = 1
# 探测可能的要复用的实例时，允许多长时间让一个正在运行的旧实例回复我们的消息
T_RUNNING_INSTANCE_REPLY = 3
# 要复用旧实例时，允许多长时间等待 shellsocket.link
T_RUNNING_INSTANCE_SHELLSOCKETLINK = 2

# OutsideServ 允许外部连接多久无消息
TOUT_EXT_CONN_NO_MESSAGE = 60
