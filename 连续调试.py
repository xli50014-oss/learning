import threading
from dataclasses import dataclass, field
from time import sleep
from typing import Optional

from maa.controller import AdbController
from maa.resource import Resource
from maa.tasker import Tasker
from maa.toolkit import Toolkit


def log(message: str) -> None:
    # 统一日志前缀，方便在控制台里筛选连续调试脚本自己的输出。
    print(f"[continuous-debug] {message}")


def task_succeeded(task_result) -> bool:
    # MAA 的任务结果对象里会带 status.succeeded，这里统一转成布尔值使用。
    return bool(task_result and getattr(task_result.status, "succeeded", False))


class TaskBinding:
    # 每个设备对应一套 controller + resource + tasker 绑定关系。
    def __init__(self, device):
        self.device = device
        self.controller: Optional[AdbController] = None
        self.tasker: Optional[Tasker] = None
        self._connect()

    def _connect(self) -> None:
        # 用设备自身的 adb 配置创建控制器。
        controller = AdbController(
            adb_path=self.device.adb_path,
            address=self.device.address,
            screencap_methods=self.device.screencap_methods,
            input_methods=self.device.input_methods,
            config=self.device.config,
        )
        # 先发起连接，再等待连接完成。
        controller.post_connection().wait()
        if not controller.connected:
            log(f"device {self.device.address} connect failed")
            return

        # 每个设备各自加载一份资源包，避免 tasker 未初始化。
        resource = Resource()
        resource.post_bundle("./resource").wait()
        if not resource.loaded:
            log(f"device {self.device.address} resource load failed")
            return

        # controller 和 resource 都准备好之后再绑定 tasker。
        tasker = Tasker()
        tasker.bind(resource, controller)
        if not tasker.inited:
            log(f"device {self.device.address} tasker init failed")
            return

        self.controller = controller
        self.tasker = tasker
        log(f"device {self.device.address} ready")


def run_task(tasker: Tasker, task_name: str, override=None) -> bool:
    # 统一执行任务入口，屏蔽 post_task / wait / get 的重复代码。
    try:
        if override is None:
            result = tasker.post_task(task_name).wait().get()
        else:
            result = tasker.post_task(task_name, override).wait().get()
    except Exception as exc:
        log(f"task {task_name} raised exception: {exc}")
        return False

    success = task_succeeded(result)
    log(f"task {task_name} -> {success}")
    return success


def stop_task(tasker: Tasker, label: str) -> None:
    # 当另一台设备还没回到可继续状态时，先尝试停止当前任务。
    try:
        tasker.post_stop().wait()
        log(f"stop {label} done")
    except Exception as exc:
        log(f"stop {label} failed: {exc}")


def build_start_override(use_alt_click: bool) -> Optional[dict]:
    # 某些英雄位需要点击另一处入口，这里只在切换到备用位时覆盖坐标。
    if not use_alt_click:
        return None
    return {"FixedClick1": {"target": [1103, 643]}}


def build_join_override(target_id: str, use_alt_click: bool) -> dict:
    # 补集结时始终要识别目标 ID；备用位时额外覆盖点击坐标。
    override = {"shibieid": {"expected": [target_id]}}
    if use_alt_click:
        override["FixedClick11"] = {"target": [1103, 532]}
    return override


def build_detect_override(hero_name: str) -> dict:
    # shibiestatues 的覆盖参数：
    # 1. 先识别当前英雄头像区域
    # 2. 再在该区域附近识别返回按钮
    # 3. have_backed 用当前英雄模板做兜底确认
    return {
        "DoubleTemplateCheck": {
            "recognition": "And",
            "all_of": [
                {
                    "sub_name": "outer_frame",
                    "recognition": "TemplateMatch",
                    "template": f"{hero_name}.png",
                    "threshold": 0.7,
                },
                {
                    "recognition": "TemplateMatch",
                    "template": "fanhui.png",
                    "roi": "outer_frame",
                    "roi_offset": [0, 0, 0, 20],
                    "threshold": 0.7,
                },
            ],
        },
        "have_backed": {"template": f"{hero_name}.png"},
    }


@dataclass
class DeviceState:
    # 一台设备在连续调试循环里的全部运行状态。
    name: str
    tasker: Tasker
    heroes: list[str]
    target_id: str
    # 当前使用 heroes 中的哪个英雄模板。
    hero_index: int = 0
    # 设备当前是否允许再次发起一轮集结。
    ready_to_start: bool = True
    # 是否等待启动一次后台识别线程。
    pending_detect: bool = False
    # 是否因为对方打断/停止，需要强制做一次识别。
    force_detect: bool = False
    # 当前后台识别线程对象。
    detect_thread: Optional[threading.Thread] = None
    # 后台识别线程写回的布尔结果。
    detect_result: Optional[bool] = None
    # 主线程与识别线程之间共享结果时使用的锁。
    detect_lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def current_hero(self) -> str:
        # 当前轮次真正参与识别的英雄模板名。
        return self.heroes[self.hero_index]

    def rotate_hero(self) -> bool:
        # 两个英雄位之间来回切换。
        # 返回值表示切换后是否落在备用位，用于决定是否覆盖点击坐标。
        self.hero_index = 1 - self.hero_index
        return self.hero_index == 1

    def can_start_detect(self) -> bool:
        # 只要有正常待检测或被强制要求检测，就可以启动检测线程。
        return self.pending_detect or self.force_detect


def detect_in_background(state: DeviceState) -> None:
    # 后台线程只做一件事：执行识别任务，并把结果写回状态对象。
    hero_name = state.current_hero
    success = run_task(state.tasker, "shibiestatues", build_detect_override(hero_name))
    with state.detect_lock:
        state.detect_result = success


def maybe_collect_detect_result(state: DeviceState) -> None:
    # 主循环里轮询后台线程；线程结束后再安全回收结果。
    thread = state.detect_thread
    if thread is None or thread.is_alive():
        return

    thread.join()
    with state.detect_lock:
        result = state.detect_result
        state.detect_result = None

    state.detect_thread = None
    state.pending_detect = False
    state.force_detect = False
    state.ready_to_start = bool(result)
    log(f"{state.name} detect finished, ready_to_start={state.ready_to_start}")


def maybe_start_detect(state: DeviceState) -> None:
    # 当设备被标记为待检测时，启动一次后台线程。
    # 如果旧线程还没结束，就不重复启动。
    if not state.can_start_detect():
        return
    if state.detect_thread is not None and state.detect_thread.is_alive():
        return

    state.detect_thread = threading.Thread(
        target=detect_in_background,
        args=(state,),
        daemon=True,
        name=f"detect-{state.name}",
    )
    state.detect_thread.start()
    state.pending_detect = False
    state.force_detect = False
    log(f"{state.name} detect started with hero={state.current_hero}")


def start_round(initiator: DeviceState, helper: DeviceState) -> None:
    # initiator 负责发起集结，helper 负责补集结。
    # 这一步只负责“发起一轮”，不直接做识别，识别留到后台线程处理。
    if not initiator.ready_to_start:
        return

    # 如果另一台设备当前还未回到可用状态，先停止它当前动作，并强制它重新识别。
    if not helper.ready_to_start:
        stop_task(helper.tasker, helper.name)
        helper.force_detect = True

    # 每发起一轮就切一次英雄位，和原脚本的交替逻辑保持一致。
    use_alt_click = initiator.rotate_hero()
    start_ok = run_task(
        initiator.tasker,
        "faqijijie_rukou",
        build_start_override(use_alt_click),
    )
    join_ok = run_task(
        helper.tasker,
        "bujijierukou",
        build_join_override(initiator.target_id, use_alt_click),
    )

    # 发起后当前设备先进入“不可再次发起”状态，等待后续识别结果决定是否恢复。
    initiator.ready_to_start = False
    initiator.pending_detect = start_ok and join_ok
    log(
        f"{initiator.name} start_round hero={initiator.current_hero} "
        f"start_ok={start_ok} join_ok={join_ok}"
    )


def main() -> None:
    # 打开 MAA 的调试输出与错误保存，方便排查识别问题。
    Tasker.set_save_draw(True)
    Tasker.set_draw_quality(90)
    Tasker.set_save_on_error(True)
    Tasker.set_stdout_level(2)

    # 这里要求至少两台 adb 设备，分别对应两边联动。
    devices = Toolkit.find_adb_devices()
    if len(devices) < 2:
        log("need at least 2 adb devices")
        return

    # 为两台设备分别建立 tasker 绑定。
    binding0 = TaskBinding(devices[0])
    binding1 = TaskBinding(devices[1])
    if not binding0.tasker or not binding1.tasker:
        log("device init failed, abort")
        return

    # 两台设备的独立状态：
    # heroes 决定交替使用的识别模板
    # target_id 决定补集结时要匹配的目标文本
    states = [
        DeviceState(
            name="device0",
            tasker=binding0.tasker,
            heroes=["liuche", "yuanyijing"],
            target_id="\u5854",
        ),
        DeviceState(
            name="device1",
            tasker=binding1.tasker,
            heroes=["huoqubing", "yuanyijing"],
            target_id="\u86c7",
        ),
    ]

    while True:
        # 先回收上一次后台识别结果，更新设备是否“可再次发起”。
        maybe_collect_detect_result(states[0])
        maybe_collect_detect_result(states[1])

        # 再尝试让两台设备分别发起各自的新一轮。
        start_round(states[0], states[1])
        start_round(states[1], states[0])

        # 最后为刚完成一轮的设备补启动识别线程。
        maybe_start_detect(states[0])
        maybe_start_detect(states[1])

        # 降低主循环空转频率，避免占满 CPU。
        sleep(1)


if __name__ == "__main__":
    # 直接运行脚本时进入连续调试主循环。
    main()
