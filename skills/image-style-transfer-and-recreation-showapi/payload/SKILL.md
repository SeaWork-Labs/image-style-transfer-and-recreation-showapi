---
name: image-style-transfer-and-recreation-showapi
description: 将参考图片经安全审核后深度解析为结构化文字描述，通过文字语义中转彻底阻断原图直传，结合用户创意重构为专业生图提示词，生成一张全新原创风格图片并输出质量评估报告；适用于图片风格转换、原创二创配图、海报插画创作、规避版权风险的图片重构场景
dependency:
  python: []
---

# 图片风格转换与原创重构

## 任务目标
- 输入一张参考图片，生成一张全新的原创风格图片，全程仅通过文字语义中转，彻底阻断原图直接传入生图模型，有效规避版权风险
- 具备合规校验、图片安全审核、视觉深度解析、提示词专业优化、高清原创图片生成、生成结果质量评估能力
- 触发场景：图片风格转换、原创二创、海报/插画创作、电商配图重构、社交媒体创意图片生成

## 能力组成

### 能力流程描述
该技能采用「审核 → 解析 → 优化 → 生成 → 轮询 → 评估」流水线，各阶段能力拆解与数据流转如下：

1. **合规校验优化**：对用户输入的创意描述进行合规校验与优化，拦截违规内容，保障全流程内容安全。
2. **图片安全审核**：对参考图片执行安全审核；若审核未通过则中止任务（最多重试1次），杜绝违规图片进入后续流程。
3. **图片视觉深度解析**：将审核通过的参考图片解析为结构化文字描述，并提取风格关键词（keywords），实现“图转文”语义中转——原图在此环节之后不再参与生成，仅文字描述继续向下流转。
4. **提示词专业优化增强**：融合结构化描述、风格关键词、用户创意描述与目标宽高比，将文字语义重构为专业生图提示词。
5. **高清原创图片生成**：以优化后的正向提示词、指定宽高比与水印配置发起高清原创图片生成任务。
6. **轮询图片生成状态**：以5秒为间隔轮询生图任务状态，最长等待1200秒，直到任务状态为 SUCCEEDED 后取得图片结果URL。
7. **生成结果质量逻辑评估**：以优化提示词为正向参考、解析产出的内容变体为负向提示词，结合用户原始创意，对生成结果进行逻辑一致性评估，输出质量评估报告。

**数据流转方式**：用户输入（img_url / prompt / aspect_ratio / watermark）→ 审核链 → 结构化描述 + 风格关键词 → 专业生图提示词 → 生图任务 → 轮询获得图片URL → 质量评估报告 → 最终输出四项结果。

**人机协作节点**：用户提供参考图片与创意描述；系统自动完成审核、解析、生成与评估；轮询阶段每轮将中间结果实时反馈给用户，最终由用户结合质量评估报告决定采纳或重新生成。

**官方能力流程图**：

![技能能力组成流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a56fe563c51f27b2a003fb9/snapshot/flow_chart/1cb780105d.jpg?t=1784087773)

### 技能能力组成流程图

```mermaid
flowchart TD
    A["用户输入<br/>img_url / prompt / aspect_ratio / watermark"] --> B["合规校验优化"]
    B --> C["图片安全审核"]
    C -->|"审核未通过（on_failure: abort）"| X["任务中止"]
    C -->|"审核通过"| D["图片视觉深度解析<br/>输出：结构化描述 + 风格关键词"]
    D --> E["提示词专业优化增强<br/>输出：专业正向生图提示词"]
    E --> F["高清原创图片生成<br/>指定宽高比 + 水印配置"]
    F --> G["轮询图片生成状态<br/>间隔5s / 超时1200s"]
    G -->|"task_status === 'SUCCEEDED'"| H["生成结果质量逻辑评估"]
    G -->|"未完成，继续轮询"| G
    H --> I["最终输出<br/>visual_description<br/>optimized_positive_prompt<br/>generated_image_url<br/>quality_evaluation_report"]
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a56fe563c51f27b2a003fb9"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现图片内容。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   获取参考图片（URL 或 Base64 编码字符串，必填），确认创意描述（选填）、目标宽高比（默认 1:1，可选 1:1、3:4、4:3、16:9、9:16）、是否需要水印（默认不需要）。

2. **异步提交生成任务**
   调用脚本异步执行图片解析、提示词优化与原创图片生成任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例：
   ```bash
   python scripts/execute_task.py --img-url "https://showapi-pub-hangzhou.oss-cn-hangzhou.aliyuncs.com/huangye/img_7b0c65ae-c9db-4608-9b7d-9dfcbbb80a5d.jpg" --prompt "保持主体与构图，转换为吉卜力动画风格，清新手绘质感" --aspect-ratio 3:4 --watermark 不需要 --async
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**，直至获取完整结果。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```

4. **等待结果完成**
   必须轮询直到完成（生图阶段内部以5秒间隔轮询状态，最长等待1200秒，请耐心等待并持续反馈进度）。

5. **结果解析与落地应用**
   提取 generated_image_url 直接使用原创图片；结合 visual_description 与 optimized_positive_prompt 理解并复现/微调风格；参考 quality_evaluation_report 判断是否采纳或重新生成。

6. **生成html页面**
   生成一个简单的html页面来融合返回的主要信息，特别是图片（generated_image_url）。

## 使用示例
### 示例1：海报风格二创
- 输入：一张实拍风景照 + 创意描述“转换为吉卜力动画风格”
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：全新吉卜力风格原创图 + 视觉解析 + 优化提示词 + 质量评估报告
- 配置要点：aspect_ratio=3:4（适配海报），watermark 按需选择

### 示例2：电商配图原创重构
- 输入：竞品商品图 + 创意描述“简约白底、高级感布光”
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：不复制原图像素的原创商品风格图，有效规避版权风险
- 配置要点：aspect_ratio=1:1（适配电商主图），watermark=不需要

### 示例3：社交媒体创意插画
- 输入：宠物照片 + 创意描述“赛博朋克霓虹夜景风格”
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：赛博朋克风原创插画 + 全套语义资产（视觉描述/提示词/质量评估）
- 配置要点：aspect_ratio 可选 16:9 或 9:16（适配横版封面/竖版短视频）

## 生成效果示例
### 描述
技能运行完成后输出四项核心结果：
- **visual_description（图片视觉解析）**：参考图片被解析后的深度结构化文字描述，包含主体、构图、光影、色彩与风格关键词；
- **optimized_positive_prompt（优化后的提示词）**：融合参考图特征与用户创意的专业正向生图提示词，可直接复用于其他生图场景；
- **generated_image_url（生成的原创图片）**：最终生成的全新原创风格图片访问地址，可直接在浏览器打开或通过 `<img>` 标签嵌入 HTML 页面展示；
- **quality_evaluation_report（质量评估报告）**：基于提示词与创作意图对生成结果的逻辑评估结论，用于判断是否采纳或重新生成。

可视化呈现方式：图片结果优先以 `<img>` 标签嵌入 HTML 展示；文字结果以 JSON / Markdown 结构化呈现。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

![生成效果案例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a56fe563c51f27b2a003fb9/snapshot/caseImgs/85eff57155.png?t=1784087706)

![生成效果案例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a56fe563c51f27b2a003fb9/snapshot/caseImgs/1019b7b9ce.png?t=1784087707)

![生成效果案例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a56fe563c51f27b2a003fb9/snapshot/caseImgs/555f4f4cbf.jpg?t=1784087707)

接口返回的 JSON 实际形态（示例数据，具体内容以真实返回为准）：
```json
{
  "showapi_res_body": {
    "visual_description": "画面主体为一只柯基犬端坐在铺满银杏叶的秋日公园木椅上，暖色侧逆光，背景浅景深虚化，胶片颗粒质感，三分法构图；风格关键词：温暖、治愈、秋日、胶片摄影",
    "optimized_positive_prompt": "a corgi sitting on a wooden park bench covered with golden ginkgo leaves, warm autumn backlight, shallow depth of field, film grain, healing atmosphere, rule of thirds, highly detailed, 8k",
    "generated_image_url": "https://oss.showapi.com/.../generated_result_xxxx.png",
    "quality_evaluation_report": "生成结果与用户创作意图高度一致：主体、构图与色彩均符合优化提示词描述，秋日暖光氛围还原到位，未出现负向提示词中的瑕疵元素，整体质量评价为优秀，可直接投入使用。"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交图片解析、提示词优化与原创图片生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## API 信息
- 任务执行接口：`POST https://route.showapi.com/flow/execute/6a56fe563c51f27b2a003fb9?appKey={你的AppKey}&mode=async`，请求体为 JSON：`{"img_url":"...","prompt":"...","aspect_ratio":"1:1","watermark":"不需要"}`
- 任务查询接口：`GET https://route.showapi.com/flow/task/query/{task_id}?appKey={你的AppKey}`

### 入参说明
| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| img_url | string | 是 | - | 参考图片URL或Base64编码字符串（同时支持URL和Base64格式） |
| prompt | string | 否 | "" | 用户对图片的理解需求描述或生图创意补充描述 |
| aspect_ratio | string | 否 | 1:1 | 生成图像的宽高比，可选值：1:1、3:4、4:3、16:9、9:16 |
| watermark | string | 否 | 不需要 | 生成的图片是否需要水印，可选值：不需要、需要 |

### 出参说明
| 字段 | 类型 | 说明 |
| --- | --- | --- |
| visual_description | string | 参考图片被解析后的深度结构化文字描述 |
| optimized_positive_prompt | string | 融合了参考图特征与用户创意的专业正向生图提示词 |
| generated_image_url | string | 最终生成的全新原创风格图片访问地址（URL） |
| quality_evaluation_report | string | 基于提示词与创作意图对生成结果进行的逻辑评估结论 |

## 异常说明
| 异常场景 | 触发条件 | 处理方式 |
| --- | --- | --- |
| AppKey 缺失 | 未设置环境变量 SHOWAPI_APP_KEY 且未交互输入 | 脚本运行时提示输入 AppKey；为空则抛出 ValueError |
| 鉴权失败 | AppKey 无效或过期 | API 返回错误信息，请重新获取 AppKey（见前置准备） |
| 图片审核未通过 | 参考图片含违规内容 | 任务自动中止（最多重试1次），请更换合规图片后重新提交 |
| 轮询超时 | 生图任务超过1200秒未完成 | 任务失败，建议简化创意描述或更换图片后重试 |
| task_id 无效 | 查询时 task_id 不存在或已过期 | API 返回错误，请核对 execute_task 返回的 task_id |
| 网络/HTTP 异常 | 请求超时、连接失败、HTTP 4xx/5xx | 脚本抛出异常并给出错误码与原因，可稍后重试 |

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
```json
{
  "showapi_res_body": {
    "visual_description": "参考图片的深度结构化文字描述",
    "optimized_positive_prompt": "融合优化后的正向生图提示词",
    "generated_image_url": "最终生成的全新原创风格图片URL",
    "quality_evaluation_report": "生成结果的质量逻辑评估综合结论"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 注意事项
1. img_url 为必填项，支持图片URL或Base64编码字符串；使用 Base64 时字符串较长，建议先存入文件再通过 `$(cat img.b64)` 方式传入，避免超出命令行长度限制。
2. 所有任务**强制异步执行**，不支持同步模式。
3. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
4. 本技能仅通过文字语义中转生成图片，原图不会直接传入生图模型，输出为全新原创图片，但商用前仍建议自行确认合规性。
5. 质量评估报告仅作参考，最终效果以实际生成图片为准。
6. 单次调用预估费用约 0.25 元（含模型推理价格）。
7. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。