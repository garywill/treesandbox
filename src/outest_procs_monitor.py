from heads import *  # 真正要import 的模块 和 自定义常量
import g  # 全局变量



# 「self_pid, start_tick, pidns(inode) = 必备认证3要素」 。仅那些能从主机读出ns目录的可以认证


_logs_should_match_soon = None

_fd_wr_alive = None
_fd_wr_seen = None
_fd_wr_heared = None
_fd_wr_wdgsee = None

_oPaSkts = None


def outest_init():
    global _logs_should_match_soon
    global _fd_wr_alive, _fd_wr_seen, _fd_wr_heared, _fd_wr_wdgsee
    global _oPaSkts

    OG.I_AM_OUTEST = True
    OG.outest_identity = (
        os.getpid(),
        os.stat('/proc/self').st_ino,
    )

    OG.procs_alive = [] # 最外层从主机/proc中读出的。NSpid, start_tick, ns(含各类，但可能无), cmdvec
    OG.procs_heared = D() # 收到过WLOG且WLOG带ready_proc_name, 但由于可能太快结束，不一定被alive捉到，那样就不进入seen. 格式为WLOG的内容
    OG.procs_seen = D() # WLOG收到信息并与alive对比上后的，NSpid(来自alive), 「self_pid, start_tick, pidns(inode) = 必备认证3要素」。可能来自WLOG的pidns_tree, pidns_depth
    OG.procs_wdgsee = D() # 格式同seen, 但只收录需要保活的

    _logs_should_match_soon = []

    _fd_wr_alive = os.open(f'{si.outest_sbxdir}/procs.alive.json', os.O_WRONLY)
    _fd_wr_seen = os.open(f'{si.outest_sbxdir}/procs.seen.json', os.O_WRONLY)
    _fd_wr_heared = os.open(f'{si.outest_sbxdir}/procs.heared.json', os.O_WRONLY)
    _fd_wr_wdgsee = os.open(f'{si.outest_sbxdir}/procs.wdgsee.json', os.O_WRONLY)

    _oPaSkts = d()
    for lyrn, fdpair in dict.items(si.oSkt_fds):
        _oPaSkts[lyrn] = socket.socket(fileno=fdpair.pa)

    # 不需等主层启动就发，保证主层收到的第一条信息是这个mainApp的命令
    tell_lyr_runsubp(si.specialLyrs.mainLyr,
        d(
            cmdvec=OG.mainApp_cmdvec,
            subp_name='mainApp',
            workdir     = OG.chosen_workdir     or OG.chosen_appItem.workdir or None,
            workdir_try = OG.chosen_workdir_try or None,
        )
    )
    OutsideServ.init()

def am_i_outest():
    if OG.I_AM_OUTEST \
    and ( OG.outest_identity == (
        os.getpid(),
        os.stat('/proc/self').st_ino,
    ) ) :
        return True
    else: return False

def non_outest():
    for name in list(globals().keys()):
        if name.startswith('_') and not name.startswith('__'):
            del globals() [name]


def _get_alive_new_sshot_from_cg() -> list:
    ps_sshot = []
    for pid in Path(f'{si.CG_SBX}/cgroup.procs').read_text().splitlines():
        if ( p_full_info := get_pinfo_by_pidpath(f'/proc/{pid}') ):
            ps_sshot.append(p_full_info)
    return ps_sshot


_t_last_update_alive = 0
def _update_procsalive(): # 只有 最外层 原进程 调用这个函数
    global _t_last_update_alive
    alive_new_sshot = _get_alive_new_sshot_from_cg()
    # NOTE 必须 既写本模块内部变量，也更新路径文件内容
    OG.procs_alive = alive_new_sshot # 写模块内部
    _write_procs_info_to_file('alive')
    _t_last_update_alive = time.monotonic()
    # log('force update')

def _loose_update_procsalive():
    if  time.monotonic() > _t_last_update_alive + T_ITV_IDLE_UPDATE_ALIVE_PROCS:
        # log('loose update')
        _update_procsalive()




def _aliveproc_and_elproc_equal(plv, pel): #plv="proc alive" | pel="proc from event log"
    if not plv.ns or not plv.ns.pid or not pel.ns or not pel.ns.pid : return False
    if plv.NSpid[-1] == pel.self_pid \
    and plv.start_tick == pel.start_tick \
    and plv.ns.pid == pel.ns.pid:
        return True
    else: return False


# def _aliveproc_and_seenproc_equal(plv, psn): # plv="proc alive" | psn="proc seen"
#     if not plv.ns or not plv.ns.pid: return False
#     if plv.NSpid[-1] == psn.self_pid \
#     and plv.start_tick == psn.start_tick \
#     and plv.ns.pid == psn.pidns :
#         return True
#     else: return False


def _conv_to_seenproc(proc_name, aliveProc, logItem): # 输入的是一对互相符合的aliveProc和logItem条目
    pidfd = None

    if proc_name in si.expected_alive_procs:
        pid = aliveProc.NSpid[0]

        inode1 = os.stat(f'/proc/{pid}').st_ino
        try: pidfd = os.pidfd_open(pid)
        except: raise_exit(f'Error trying to open pidfd of subp {proc_name}')
        inode2 = os.stat(f'/proc/{pid}').st_ino
        CHK(inode1==inode2, f'inode changed during fetch pidfd of subp {proc_name}')

        pinfo = get_pinfo_by_pidpath(f'/proc/{pid}')
        CHK( pinfo, f'Could not get proc info during fetch pidfd of subp {proc_name}')
        CHK( pinfo.ns and pinfo.ns.pid, f'Could not confirm pidns during fetch pidfd of subp {proc_name}')
        CHK( pinfo.NSpid[-1] == logItem.self_pid, f'self_pid not match during fetch pidfd of subp {proc_name}')
        CHK( pinfo.start_tick == logItem.start_tick, f'start_tick not match during fetch pidfd of subp {proc_name}')
        CHK( pinfo.ns.pid == logItem.ns.pid, f'pidns not match during fetch pidfd of subp {proc_name}')
        # TODO 在子层每个wlog处添加等待确认最外层拿了pidfd
    return D(
        NSpid = aliveProc.NSpid,
        pidns_tree = logItem.pidns_tree,
        pidns_depth = logItem.pidns_depth,
        start_tick = logItem.start_tick,
        pidns = logItem.ns.pid,
        self_pid = logItem.self_pid,
        pidfd = pidfd,
    )


def sbx_exit_broadcast():
    CHK( am_i_outest(), "Called sbx_exit_broadcast() without valid outest check", 'warn') # 可能会在初始化之前被调用
    for lyrname in si.expected_alive_layers:
        _sendmsg_to_lyr(lyrname, d(action='sbx_exit'), loose=True)


def _sendmsg_to_lyr(lyrname, msgobj, loose=False):
    CHK( am_i_outest(), "Called _sendmsg_to_lyr() without valid outest check", 'warn' if loose else 'raise_exit')
    try:
        _oPaSkts[lyrname].send(json.dumps(msgobj).encode())
    except Exception as err:
        if loose: log_warn(f"Sending message to {lyrname} was not successful: {err}")
        else: raise


def tell_lyr_runsubp(lyrname, subpItem):
    CHK( am_i_outest(), "Only outest can call this")
    _sendmsg_to_lyr(lyrname, d(action='run_subp', subpItem=subpItem) )


def _symlink_into_sbxdir(dest, file_in_sbxdir): # 创建软链，从外部，链到本沙箱实例目录内的文件
    linkto = napath(f'{si.outest_sbxdir}/{file_in_sbxdir}')
    CHK( not Path(linkto).is_dir(), f'For safety, linking to directories is not allowed')
    symlink(linkto, dest)


def _symlink_from_sbxdir_to_in_proc_rootfs(slk_name, to_proc_name, target_in_proc_rootfs): # 创建软链，从本沙箱实例目录内, 链到本沙箱的进程的 rootfs 里的某文件
    pid = get_procs_seen()[to_proc_name].NSpid[0]
    real_linkto = napath(f'/proc/{pid}/root/{target_in_proc_rootfs}')
    CHK( not Path(real_linkto).is_dir(), f'For safety, linking to directories is not allowed')
    symlink(real_linkto, f'{si.outest_sbxdir}/into.{to_proc_name}.{slk_name}.link')


def _custom_action_when_procname_seen(proc_name):
    if proc_name == 'userns_unpri':
        g.userns_unpri = get_userns_unpri()
    if proc_name in ['xephyr', 'xwayland', 'xvfb']:
        _symlink_from_sbxdir_to_in_proc_rootfs('x11socket', proc_name, f'/tmp/.X11-unix/X{si.newXId}')
        _symlink_into_sbxdir(f'/tmp/.X11-unix/X{si.newXId}', f'into.{proc_name}.x11socket.link')
        cleanup_symlinks_to_rm.add(f'/tmp/.X11-unix/X{si.newXId}')
    if proc_name == 'weston':
        _symlink_from_sbxdir_to_in_proc_rootfs('waylandsocket', proc_name, f'{si.sbx_XDG_R_D}/wayland-{si.newXId}')
        _symlink_into_sbxdir(f'{si.host_XDG_R_D}/wayland-{si.newXId}', f'into.{proc_name}.waylandsocket.link')
        cleanup_symlinks_to_rm.add(f'{si.host_XDG_R_D}/wayland-{si.newXId}')
    if proc_name.startswith('shareshell_'):
        shellId = proc_name.removeprefix('shareshell_')
        _symlink_from_sbxdir_to_in_proc_rootfs('shellsocket', proc_name, f'/sbxdir/temp/shareshell.{shellId}.socket')
    for bItem in (si.bridges or []):
        _check_bridges_condition_and_do(proc_name, bItem)


def _check_bridges_condition_and_do(proc_name, bItem):
    seefrom = bItem.real_seefrom
    seeto   = bItem.real_seeto
    bridge_name = bItem.bridge_name
    condition = ['userns_unpri',  seefrom, seeto]
    if proc_name in condition:
        if set(condition).issubset(set(dict.keys( get_procs_seen() ))):
            log(f'Creating bridge {bridge_name}')
            seefrom_pid         = get_procs_seen()[seefrom].NSpid[0]
            seeto_pid   = get_procs_seen()[seeto].NSpid[0]
            pidfd_seefrom        = os.pidfd_open(seefrom_pid)
            pidfd_seeto   = os.pidfd_open(seeto_pid)
            ns_seefrom        = get_nstypes(f'/proc/{seefrom_pid}/ns')
            ns_seeto   = get_nstypes(f'/proc/{seeto_pid}/ns')
            PID1, _ = fork( proc_dispname='bridge', loghead=bridge_name, cut_stdin=True,
                           close_fds=True,
                           close_keep_fds=[si.file_fds.layerslog_a, si.file_fds.procs_wdgsee, pidfd_seefrom,  pidfd_seeto, g.userns_unpri.usernsfd],
                           set_fds_CLOEXEC=True )
            if PID1 == 0: # 第一个子进程.因为之前创建layer1时unshare过，这里已经是与layer1同pidns
                # TODO 判断其他ns种类，如果不同，也要setns过去
                os.setns(pidfd_seefrom, unshrflg(d(pid=1)))

                PID2, _ = fork(loghead=f'{loghead}F', cut_stdin=True)
                if PID2 == 0 : # 第二个子进程（孙进程). 与seefrom同pidns
                    mypid = os.getpid()

                    os.setns(pidfd_seefrom, unshrflg(d(mnt=1))) # 先改一次mnt ns ， 等下还要改


                    for lkItem in (bItem.create_links or []) :
                        path = napath(lkItem)
                        symlink(f'/proc/{mypid}/root/{path.lstrip("/")}', path)

                    start_tick=get_start_tick('/proc/self/stat')
                    ns = get_nstypes(f'/proc/self/ns') # 这还不是最终的，还要改

                    ns.mnt = ns_seeto.mnt
                    os.setns(pidfd_seeto, unshrflg(d(mnt=1))) # 在这之后就不可以获得自己的ns或start_tick信息

                    ns.user = g.userns_unpri.usernsino
                    wlog('bridge_start',
                         ready_proc_name=bridge_name ,
                         self_pid=mypid,
                         start_tick=start_tick,
                         ns=ns,
                    )
                    wait_outest_take_pidfd(bridge_name)
                    close_3ge_fds(keep_fds=[g.userns_unpri.usernsfd])
                    os.setns(g.userns_unpri.usernsfd, unshrflg(d(user=1))) # 在这之后无法setns NOTE 在这之前应该关闭重要fd


                    drop_caps(no_textcheck_after_dropcap=True)
                    execvp('sleep', [f"{si.sandbox_name}_{bridge_name}", 'infinity' ])
                    errmsg = f'Bridge exec unsuccessful {bItem}'
                    # wlog('error', errmsg=errmsg) # fd已关闭，无法wlog('error')
                    raise_exit(errmsg, no_cleanup=True)

                # 第一个子进程
                # log('First child process exiting')
                os._exit(0)
            # 原最外层进程
            # log('最外层完成桥的创建')
            os.close(pidfd_seefrom)
            os.close(pidfd_seeto)


def _find_alive_proc_matching_logitem(elp):
    for proc in get_procs_alive(): # 在存在进程列表中查找，看有没有这个
        if _aliveproc_and_elproc_equal(proc, elp):
            return proc


def _add_keyval_to_procs_record(procsType, key, val): # dict, 不包括alive
    CHK(procsType in ['seen', 'heared', 'wdgsee'], 'Unknown procsType')
    # NOTE 必须 既写本模块内部变量，也更新路径文件内容
    getattr(OG, 'procs_' + procsType ) [key] = val
    _write_procs_info_to_file(procsType)


def _put_proc_into_seenlist(proc_name, seenProc, logItem):
    _add_keyval_to_procs_record('seen', proc_name, seenProc)
    if logItem in _logs_should_match_soon: # 上次已经加入了注意名单，现在可以移出注意名单
        log(f'Removing this log from the unrecognized log list {logItem}')
        _logs_should_match_soon.remove(logItem)
    if proc_name in si.expected_alive_procs:
        _add_keyval_to_procs_record('wdgsee', proc_name, seenProc)
    _custom_action_when_procname_seen(proc_name)


def _got_a_ready_proc_log(logItem): # 被调用时，说明一个进程有了logItem出现
    proc_name = logItem.ready_proc_name
    _add_keyval_to_procs_record('heared', proc_name, logItem)
    # 判断这个进程是否已经在aliveProcs的列表里
    if (aliveProc := _find_alive_proc_matching_logitem(logItem) ):
        seenProc = _conv_to_seenproc(proc_name, aliveProc, logItem)
        _put_proc_into_seenlist(proc_name, seenProc, logItem)
    else: # 不在aliveProcs列表里：1.可能暂时来不及出现，允许等下个周期再出现 2.若已经不是第1个周期，则判断进程死亡
        if proc_name not in si.expected_alive_procs : # 看门狗不用管这个进程
            return
        if logItem not in _logs_should_match_soon: # 可能暂时来不及出现，允许等下个周期再出现
            log(f'Adding this log to the unrecognized log list {logItem}')
            _logs_should_match_soon.append(logItem)
        else: # 已经不是第1个周期，则判断进程死亡
            log(f'Received message for {proc_name} start, but never found alive. Assume it died')
            sys.exit()


def _get_and_parse_new_wlog():
    new_logs = WlogReader.readnew()
    logs_to_proceed = _logs_should_match_soon + new_logs
    if len(logs_to_proceed) > 0:
        _update_procsalive()
    for logItem in logs_to_proceed:
        logItem = dn(logItem)

        if logItem.event == 'error':
            log(f'Received error message from {logItem.logger}: {logItem.errmsg}')
            sys.exit(1)

        if logItem.ready_proc_name :
            _got_a_ready_proc_log(logItem)


def _write_procs_info_to_file(procsType):
    CHK(procsType in ['alive', 'seen', 'heared', 'wdgsee'], 'Unknown procsType')
    write_to_fd_override(
        globals()['_fd_wr_' + procsType] ,
        jsondumps_mycompat( getattr(OG, 'procs_' + procsType ) )
    )


def outest_wdg(): # 看看那些已经在 procs_wdgsee 列表中的进程还存活吗
    CHK( am_i_outest(), "Only outest can call this")
    _get_and_parse_new_wlog()
    _loose_update_procsalive()
    for proc_name, psn in dict.items(get_procs_wdgsee()):
        pidfd = psn.pidfd
        readable, _, wrong = select.select([pidfd], [], [pidfd], 0)
        if wrong: raise_exit(f'Error when trying to poll pidfd of subp {proc_name}')
        elif readable:
            log(f'{proc_name} is no longer alive, watchdog terminating sandbox')
            sys.exit()

        # for plv in get_procs_alive():
        #     if _aliveproc_and_seenproc_equal(plv, psn):
        #         break
        # else:
        #     log(f'{proc_name} is no longer alive, watchdog terminating sandbox')
        #     sys.exit()
    OutsideServ.one_loop_task()
