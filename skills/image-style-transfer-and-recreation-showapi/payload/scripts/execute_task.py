#!/usr/bin/env python3
"""
图片风格转换与原创重构 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --img-url "参考图片URL或Base64" --prompt "创意描述" --async

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    img_url: str,
    prompt: str = "",
    aspect_ratio: str = "1:1",
    watermark: str = "不需要",
    mode: str = "async"
) -> dict:
    """
    执行图片风格转换与原创重构任务

    Args:
        img_url: 参考图片URL或Base64编码字符串（必填，同时支持URL和Base64格式）
        prompt: 用户对图片的理解需求描述或生图创意补充描述
        aspect_ratio: 生成图像的宽高比，可选 1:1, 3:4, 4:3, 16:9, 9:16，默认 1:1
        watermark: 生成的图片是否需要水印，可选 不需要 / 需要，默认 不需要
        mode: 调用模式 async 或 sync（本技能推荐/强制使用 async）

    Returns:
        dict: 包含 showapi_res_body（含 task_id）、showapi_res_code 等字段的响应
    """
    # 1. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 2. 入参校验与数据清洗
    if not img_url or not str(img_url).strip():
        raise ValueError("img_url 不能为空：请提供参考图片URL或Base64编码字符串。")
    img_url = str(img_url).strip()

    valid_aspect_ratios = {"1:1", "3:4", "4:3", "16:9", "9:16"}
    if aspect_ratio not in valid_aspect_ratios:
        raise ValueError(
            f"aspect_ratio 取值无效：{aspect_ratio}，可选值：1:1、3:4、4:3、16:9、9:16"
        )

    valid_watermarks = {"不需要", "需要"}
    if watermark not in valid_watermarks:
        raise ValueError(f"watermark 取值无效：{watermark}，可选值：不需要、需要")

    # 3. 构建请求
    url = "https://route.showapi.com/flow/execute/6a56fe563c51f27b2a003fb9"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体（prompt 为选填项，为空时不传）
    payload = {
        "img_url": img_url,
        "aspect_ratio": aspect_ratio,
        "watermark": watermark
    }
    if prompt and str(prompt).strip():
        payload["prompt"] = str(prompt).strip()

    # 4. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 5. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 6. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="图片风格转换与原创重构 - 执行任务")
    parser.add_argument("--img-url", "-i", required=True,
                        help="参考图片URL或Base64编码字符串（必填，同时支持URL和Base64格式）")
    parser.add_argument("--prompt", "-p", default="",
                        help="用户对图片的理解需求描述或生图创意补充描述")
    parser.add_argument("--aspect-ratio", "-a", default="1:1",
                        choices=["1:1", "3:4", "4:3", "16:9", "9:16"],
                        help="生成图像的宽高比，默认1:1")
    parser.add_argument("--watermark", "-w", default="不需要",
                        choices=["不需要", "需要"],
                        help="生成的图片是否需要水印，默认不需要")
    parser.add_argument("--async", dest="mode", action="store_const",
                        const="async", default="sync", help="使用异步模式")

    args = parser.parse_args()

    result = execute_task(
        img_url=args.img_url,
        prompt=args.prompt,
        aspect_ratio=args.aspect_ratio,
        watermark=args.watermark,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()