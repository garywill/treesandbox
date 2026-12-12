from heads import *  # 真正要import 的模块 和 自定义常量
import g  # 全局变量





def daemon_outest():
    # TODO 等待5秒，等待主app启动的信号，否则退出
    set_proc_dispname(f'{si.sandbox_name}_TSBX_outest_{si.instance_name}'[:15])
    register_sig_handlers(outest=True)

    WlogReader.init()
    i_am_outest()

    t0 = time.monotonic()
    if g.uc.gui not in ['xpra', 'xpra-weston-xwayland'] :
        T = T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_1
    else:
        T = T_ALL_SUBPS_SHOULD_STARTUP_COMPLETE_2
    while True:
        outest_wdg()

        if time.monotonic() >= t0 + T:
            A = set(dict.keys(get_procs_heared() ))
            B = set(si.expected_alive_procs) # TODO 区分expected_heared_procs , 应用 noWdg=1选项给subprocs
            if not B.issubset(A):
                warn_exit(f'Did not receive startup messages for {list(B-A)} processes within the timeout, assuming sandbox startup was not completely successful')

        if g.sig_say_exit: sbx_exit_broadcast()

        if not exist_childtree(): sys.exit()

        time.sleep(PERIOD_OUTEST_LOOP)



lasttick_havechd = 0
lasttick_clipbd = 0
def daemon_pidnsleader():
    global lasttick_havechd , lasttick_clipbd
    CHK( os.getpid() == 1, f"{tlcfg.layer_name} detected its own PID is not 1 (should be 1)")
    PidnsleaderListener.i_am_pidnsleader()
    PERIOD = PERIOD_PIDNSLEADER_LOOP
    while True:
        if g.sig_say_exit: sys.exit()

        if (msg_from_outest := PidnsleaderListener.readmsg_from_outest() ):
            if msg_from_outest.action == 'sbx_exit':
                sys.exit()
            elif msg_from_outest.action == 'run_subp':
                layer_run_subp(no_wait=True,  **msg_from_outest.subpItem )

                if tlcfg.is_mainlyr: # 默认认为收到过的第一个run_subp指令就是mainApp
                    PidnsleaderListener.MainApp_Ever_Started = True

        if tlcfg.is_mainlyr and PidnsleaderListener.MainApp_Ever_Started :
            if not si.idleKeepSbxTime:
                if not exist_childtree() : sys.exit()
            else: # si.idleKeepSbxTime > 0:
                if exist_childtree()  :
                    lasttick_havechd = time.monotonic()
                else:
                    tick_diff = time.monotonic() - lasttick_havechd
                    if tick_diff%1 <= PERIOD: log(f'{int(tick_diff)}/{si.idleKeepSbxTime} Main layer idle, will terminate sandbox if idle for long')
                    if time.monotonic() > lasttick_havechd+si.idleKeepSbxTime: sys.exit()

        for taskItem in (tlcfg.daemon_tasks or []):
            if taskItem.task == 'sync_clipbd' and time.monotonic() > lasttick_clipbd + T_CLIPBD_ITV: # NOTE 间隔要够大，比其超时时间大
                ClipboardSyncer.one_loop_task()
                lasttick_clipbd = time.monotonic()

        time.sleep(PERIOD)

class PidnsleaderListener():
    I_AM_PIDNSLEADER=None
    MainApp_Ever_Started=False # 是否收到过来自最外层的mainApp的启动命令（仅主层使用）
    @classmethod
    def i_am_pidnsleader(cls):
        cls.I_AM_PIDNSLEADER=True
        cls.oChdSkt = socket.socket(fileno=si.oSkt_fds[tlcfg.layer_name].chd)
    @classmethod
    def readmsg_from_outest(cls):
        ready, _, wrong = select.select([cls.oChdSkt], [], [cls.oChdSkt], 0)
        if wrong: raise_exit('Unknown error while trying to read message from outest')
        elif ready: return d(json.loads( cls.oChdSkt.recv(300_000).decode() ) )


def D_cont_dn(obj):
    result = D()
    for key,val in enumerate(obj): result[key] = dn(val)
    return result

def get_procs_alive() -> list:
    if OG.I_AM_OUTEST:  return OG.procs_alive
    else: return [dn(x) for x in read_all_from_fd_then_jsonloads(si.file_fds.procs_alive) ]

def get_procs_seen():
    if OG.I_AM_OUTEST:  return OG.procs_seen
    else: return D_cont_dn(read_all_from_fd_then_jsonloads(si.file_fds.procs_seen) )

def get_procs_heared():
    if OG.I_AM_OUTEST:  return OG.procs_heared
    else: return D_cont_dn(read_all_from_fd_then_jsonloads(si.file_fds.procs_heared) )

def get_procs_wdgsee():
    if OG.I_AM_OUTEST:  return OG.procs_wdgsee
    else: return D_cont_dn(read_all_from_fd_then_jsonloads(si.file_fds.procs_wdgsee) )

def get_procs_permited() -> list:
    if OG.I_AM_OUTEST:  return OG.procs_permited
    else: return [x for x in read_all_from_fd_then_jsonloads(si.file_fds.procs_permited) ]



# TODO def get_pUniqId()
def get_nstypes(nsdir_path):
    return D({nstype:os.stat(f'{nsdir_path}/{nstype}').st_ino for nstype in os.listdir(nsdir_path)})

def get_start_tick(statfile_path): # 返回的是字符串，不是数字
    return Path(statfile_path).read_text().split(') ')[-1].split(' ')[22-1-2]  # stat文件里的第22个字段是进程开始时间（cpu tick）， 去掉前两个字段

def get_NSpid_arr(status_file_path) -> list:
    for line in Path(status_file_path).read_text().splitlines():
        if line.startswith("NSpid:"):
            return [int(x) for x in line.split()[1:]]

def get_pinfo_by_pidpath(pidpath):
    try:
        res = D()
        inode1 = os.stat(pidpath).st_ino
        res.comm = Path(f'{pidpath}/comm').read_text().strip()
        res.NSpid = get_NSpid_arr(f'{pidpath}/status')
        res.start_tick = get_start_tick(f'{pidpath}/stat')
        try:    res.ns = get_nstypes(f'{pidpath}/ns')
        except: res.ns = dn()
        res.cmdvec = Path(f'{pidpath}/cmdline').read_text().strip('\x00').split('\x00')
        inode2 = os.stat(pidpath).st_ino
        if inode1 != inode2: return None
        return res
    except: return None
