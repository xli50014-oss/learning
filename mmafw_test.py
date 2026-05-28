import threading
from time import sleep

from maa.toolkit import Toolkit
from maa.controller import AdbController
from maa.tasker import Tasker
from maa.resource import Resource


class CreateTask:
    def __init__(self, device):
        self.device = device
        self.task = None
        self.CreateController()

    def CreateController(self):
        controller = AdbController(
            adb_path=self.device.adb_path,
            address=self.device.address,
            screencap_methods=self.device.screencap_methods,
            input_methods=self.device.input_methods,
            config=self.device.config)
        controller.post_connection().wait()
        if not controller.connected:
            print(f"设备 连接失败")
            return
        resource = Resource()
        resource.post_bundle("./resource").wait()
        self.task = Tasker()
        self.task.bind(resource, controller)


def get_task_detail(device_task, result_container, index, override=None):
    """在线程中执行任务"""
    if override is None:
        result = device_task.post_task("shibiestatues").wait().get()
    else:
        result = device_task.post_task("shibiestatues", override).wait().get()
    print("已识别到回城")
    print(result_container[index])
    result_container[index] = result


def main():
    Tasker.set_save_draw(True)
    Tasker.set_draw_quality(90)
    Tasker.set_save_on_error(True)
    device0_hero = ["liuche", "yuanyijing"]
    device1_hero = ["huoqubing", "yuanyijing"]
    ID = ["填1", "蛋"]

    results = [True, True]
    results2 =[False, False]
    devices = Toolkit.find_adb_devices()
    if len(devices) < 2:
        print("需要至少2个ADB设备")
        return

    device0_task0 = CreateTask(devices[0])
    device1_task1 = CreateTask(devices[1])
    device0_task = device0_task0.task
    device1_task = device1_task1.task

    task_detail0 = False
    task_detail1 = False
    hero_shift = 0
    hero_shift1 = 0
    override_config1 = {
        "DoubleTemplateCheck": {"all_of": [
            {
                "sub_name": "outer_frame",
                "recognition": "TemplateMatch",
                "template": device0_hero[hero_shift] + ".png",
                "threshold": 0.79
            },
            {
                "recognition": "TemplateMatch",
                "template": "fanhui.png",
                "roi": "outer_frame",
                "threshold": 0.9
            }
        ]}
    }

    # if task_detail0 == False:
    #     if hero_shift == 0:
    #         hero_shift += 1
    #     elif hero_shift == 1:
    #         hero_shift -= 1

    thread1 = threading.Thread(target=get_task_detail, args=(device0_task, results, 0, override_config1))
    thread1.start()
    # while True:
    #     if results[0] == True:
    #         if results[1] == False:
    #             stop_job = device0_task.post_stop()
    #             stop_job.wait()
    #             task_detail1 = True
    #
    #         if hero_shift == 1:
    #             # 使用 TaskJob.override_pipeline() 或 Resource.override_pipeline()
    #             override_config = {
    #                 "FixedClick1": {"target": [1103, 643]}
    #             }
    #             device0_task.post_task("faqijijie_rukou", override_config).wait().get()
    #
    #             override_config1 = {
    #                 "FixedClick11": {"target": [1103, 532]},
    #                 "shibieid": {"expected": [ID[0]]}
    #             }
    #             device1_task.post_task("bujijierukou", override_config1).wait().get()
    #         override_config1 = {
    #             "shibieid": {"expected": [ID[0]]}
    #         }
    #         device0_task.post_task("faqijijie_rukou").wait().get()
    #         device1_task.post_task("bujijierukou", override_config1).wait().get()
    #         results2[0] = True
    #
    #     if results[1] == True:
    #         if results[0] == False:
    #             stop_job = device1_task.post_stop()
    #             stop_job.wait()
    #             task_detail0 = True
    #
    #             if hero_shift1 == 1:
    #                 override_config = {
    #                     "FixedClick1": {"target": [1103, 643]}
    #                 }
    #                 device0_task.post_task("faqijijie_rukou", override_config).wait().get()
    #
    #                 override_config1 = {
    #                     "FixedClick11": {"target": [1103, 532]},
    #                     "shibieid": {"expected": [ID[1]]}
    #                 }
    #                 device1_task.post_task("bujijierukou", override_config1).wait().get()
    #
    #         override_config1 = {
    #             "shibieid": {"expected": [ID[1]]}
    #         }
    #         device1_task.post_task("faqijijie_rukou").wait().get()
    #         device0_task.post_task("bujijierukou", override_config1).wait().get()
    #         results2[1] = True
    #
    #     if results2[0] == True or task_detail0 == True:
    #         print("启动1检测")
    #         # 使用 TaskJob.override_pipeline() 需要先获取任务
    #         override_config1={
    #             "DoubleTemplateCheck": {"all_of": [
    #                 {
    #                     "sub_name": "outer_frame",
    #                     "recognition": "TemplateMatch",
    #                     "template": device0_hero[hero_shift] + ".png",
    #                     "threshold": 0.79
    #                 },
    #                 {
    #                     "recognition": "TemplateMatch",
    #                     "template": "fanhui.png",
    #                     "roi": "outer_frame",
    #                     "threshold": 0.7
    #                 }
    #             ]}
    #         }
    #
    #         if task_detail0 == False:
    #             if hero_shift == 0:
    #                 hero_shift += 1
    #             elif hero_shift == 1:
    #                 hero_shift -= 1
    #
    #         thread1 = threading.Thread(target=get_task_detail, args=(device0_task, results, 0,override_config1))
    #         thread1.start()
    #         task_detail0 = False
    #         results[0] = False
    #         results2[0] = False
    #     if results2[1] == True or task_detail1 == True:
    #         print("启动2检测")
    #         override_config1={
    #             "DoubleTemplateCheck": {"all_of": [
    #                 {
    #                     "sub_name": "outer_frame",
    #                     "recognition": "TemplateMatch",
    #                     "template": device1_hero[hero_shift1] + ".png",
    #                     "threshold": 0.79
    #                 },
    #                 {
    #                     "recognition": "TemplateMatch",
    #                     "template": "fanhui.png",
    #                     "roi": "outer_frame",
    #                     "threshold": 0.7
    #                 }
    #             ]}
    #         }
    #
    #         if task_detail1 == False:
    #             if hero_shift1 == 0:
    #                 hero_shift1 += 1
    #             elif hero_shift1 == 1:
    #                 hero_shift1 -= 1
    #
    #                 # 修正：使用 device1_task 而不是 device0_task
    #         thread2 = threading.Thread(target=get_task_detail, args=(device1_task, results, 1,override_config1))
    #         thread2.start()
    #         task_detail1 = False
    #         results[1] = False
    #         results2[1] = False
    #     print("所有设备任务执行完成")
    #     sleep(1)  # 修正：睡眠1秒而不是1000秒
    #
    # print("所有设备任务执行完成")


if __name__ == "__main__":
    main()