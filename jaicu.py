import cv2
import numpy as np
import os


def bold_black_text(image_path, output_path=None, kernel_size=3, iterations=1):
    """
    将图片中的黑色字体加粗

    参数:
        image_path: 输入图片路径
        output_path: 输出图片路径（如果为None，则显示图片）
        kernel_size: 形态学操作的内核大小（奇数，默认3）
        iterations: 膨胀迭代次数（越大字体越粗，默认1）
    """
    # 读取图片
    img = cv2.imread(image_path)
    if img is None:
        print(f"错误：无法读取图片 {image_path}")
        return None

    # 转换为灰度图
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 二值化：将黑色字体分离出来
    # 使用OTSU自动阈值，更适合处理不同光照条件的图片
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 创建内核
    kernel = np.ones((kernel_size, kernel_size), np.uint8)

    # 膨胀操作使字体加粗
    dilated = cv2.dilate(binary, kernel, iterations=iterations)

    # 将加粗后的字体合并回原图
    result = img.copy()
    result[dilated == 255] = [0, 0, 0]  # 将膨胀后的区域设置为黑色

    # 保存结果
    if output_path:
        cv2.imwrite(output_path, result)
        print(f"✓ 已保存: {output_path}")

    return result


# 主程序 - 处理当前目录下的1.jpg文件
if __name__ == "__main__":
    # 输入文件路径
    input_file = "1.jpg"
    output_file = "1_bold.jpg"  # 输出到当前目录

    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误：找不到文件 {input_file}")
        print(f"当前目录: {os.getcwd()}")
        print("请确保1.jpg文件在当前目录下")
    else:
        print(f"开始处理: {input_file}")
        print(f"当前目录: {os.getcwd()}")

        # 方式1：使用默认参数（适合大多数情况）
        result = bold_black_text(input_file, output_file, kernel_size=3, iterations=3)

        # 如果效果不理想，可以尝试调整参数
        # 方式2：更粗的字体
        # result = bold_black_text(input_file, "1_bold_thick.jpg", kernel_size=5, iterations=2)

        # 方式3：较细的字体
        # result = bold_black_text(input_file, "1_bold_light.jpg", kernel_size=3, iterations=1)

        if result is not None:
            print("\n处理完成！")
            print(f"输入文件: {input_file}")
            print(f"输出文件: {output_file}")