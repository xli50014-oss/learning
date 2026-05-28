import maa
from maa.resource import Resource
from maa.controller import AdbController
from maa.tasker import Tasker
from maa.toolkit import Toolkit
import cv2


def main():
    resource = Resource()
    resource.post_bundle("./resource").wait()

    if not resource.loaded:
        print("资源加载失败")
        return
    print("资源加载成功")

    # 2. 连接设备
    devices = Toolkit.find_adb_devices()
    if not devices:
        print("未找到ADB设备")
        return

    device = devices[0]
    controller = AdbController(
        adb_path=device.adb_path,
        address=device.address,
        screencap_methods=device.screencap_methods,
        input_methods=device.input_methods,
        config=device.config
    )
    controller.post_connection().wait()

    if not controller.connected:
        print("设备连接失败")
        return
    print("连接成功")
    image = controller.post_screencap().wait().get()
    if image is not None:
        cv2.imwrite("emulator_capture.png", image)
        print(f"截图成功！已保存。")

    # 3. 创建任务执行器
    tasker = Tasker()
    # 在创建tasker前设置
    Tasker.set_save_draw(True)
    Tasker.set_stdout_level(2)  # 显示更多日志
    tasker.bind(resource, controller)

    if not tasker.inited:
        print("Tasker初始化失败")
        return

    #4. 执行任务
    task_detail = tasker.post_task("findiamond").wait().get()

    if task_detail and task_detail.status.succeeded:
        print("任务执行成功")
    else:
        print(f"任务执行失败，状态: {task_detail.status if task_detail else 'None'}")



if __name__ == "__main__":
    main()