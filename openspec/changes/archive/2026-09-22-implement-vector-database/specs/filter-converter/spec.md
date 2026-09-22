## ADDED Requirements

### Requirement: 过滤对象转换（多后端）

FilterConverter SHALL 将统一过滤对象（dict）转换为 Milvus 表达式字符串或 ChromaDB 过滤对象。

#### Scenario: 转换为 Milvus 表达式
- **WHEN** 调用 to_milvus_expr({"age": 18})
- **THEN** 系统返回 "age == 18"

#### Scenario: 转换为 ChromaDB 过滤
- **WHEN** 调用 to_chroma_filter({"age": 18})
- **THEN** 系统返回 {"age": {"$eq": 18}}

#### Scenario: 空过滤对象报错
- **WHEN** 调用 to_milvus_expr({}) 或 to_chroma_filter({})
- **THEN** 系统抛出 ValueError 提示 "Filter cannot be empty"

### Requirement: 比较操作符

FilterConverter SHALL 支持所有比较操作符。

#### Scenario: 等于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$eq": 18}})
- **THEN** 系统返回 "age == 18"

#### Scenario: 不等于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$ne": 18}})
- **THEN** 系统返回 "age != 18"

#### Scenario: 大于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$gt": 18}})
- **THEN** 系统返回 "age > 18"

#### Scenario: 大于等于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$gte": 18}})
- **THEN** 系统返回 "age >= 18"

#### Scenario: 小于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$lt": 60}})
- **THEN** 系统返回 "age < 60"

#### Scenario: 小于等于操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$lte": 60}})
- **THEN** 系统返回 "age <= 60"

### Requirement: 集合操作符

FilterConverter SHALL 支持 in 和 not in 操作符。

#### Scenario: in 操作符
- **WHEN** 调用 to_milvus_expr({"city": {"$in": ["北京", "上海", "深圳"]}})
- **THEN** 系统返回 'city in ["北京", "上海", "深圳"]'

#### Scenario: not in 操作符
- **WHEN** 调用 to_milvus_expr({"status": {"$nin": ["deleted", "archived"]}})
- **THEN** 系统返回 'status not in ["deleted", "archived"]'

#### Scenario: in 操作符值不是列表
- **WHEN** 调用 to_milvus_expr({"city": {"$in": "北京"}})
- **THEN** 系统抛出 ValueError 提示 "requires a list"

#### Scenario: in 操作符空列表
- **WHEN** 调用 to_milvus_expr({"city": {"$in": []}})
- **THEN** 系统抛出 ValueError 提示 "at least one value"

### Requirement: 逻辑操作符

FilterConverter SHALL 支持 and、or、not 逻辑操作符。

#### Scenario: 隐式 and（多字段）
- **WHEN** 调用 to_milvus_expr({"age": 18, "city": "北京"})
- **THEN** 系统返回 'age == 18 and city == "北京"'

#### Scenario: 显式 and 操作符
- **WHEN** 调用 to_milvus_expr({"$and": [{"age": {"$gte": 18}}, {"age": {"$lt": 60}}]})
- **THEN** 系统返回 "(age >= 18 and age < 60)"

#### Scenario: or 操作符
- **WHEN** 调用 to_milvus_expr({"$or": [{"city": "北京"}, {"city": "上海"}]})
- **THEN** 系统返回 '(city == "北京" or city == "上海")'

#### Scenario: not 操作符
- **WHEN** 调用 to_milvus_expr({"$not": {"deleted": True}})
- **THEN** 系统返回 "not (deleted == true)"

#### Scenario: 单条件 and 不加括号
- **WHEN** 调用 to_milvus_expr({"$and": [{"age": 18}]})
- **THEN** 系统返回 "age == 18"（不加多余括号）

#### Scenario: 单条件 or 不加括号
- **WHEN** 调用 to_milvus_expr({"$or": [{"age": 18}]})
- **THEN** 系统返回 "age == 18"（不加多余括号）

### Requirement: 嵌套逻辑

FilterConverter SHALL 支持任意深度的逻辑嵌套。

#### Scenario: and 嵌套 or
- **WHEN** 调用 to_milvus_expr({"$and": [{"age": {"$gte": 18}}, {"$or": [{"city": "北京"}, {"remote": True}]}]})
- **THEN** 系统返回 '(age >= 18 and (city == "北京" or remote == true))'

#### Scenario: or 嵌套 and
- **WHEN** 调用 to_milvus_expr({"$or": [{"priority": "high"}, {"$and": [{"priority": "medium"}, {"score": {"$gte": 0.8}}]}]})
- **THEN** 系统返回 '(priority == "high" or (priority == "medium" and score >= 0.8))'

#### Scenario: 三层嵌套
- **WHEN** 调用包含三层嵌套的复杂过滤对象
- **THEN** 系统正确生成带括号的表达式

### Requirement: 值类型支持

FilterConverter SHALL 支持字符串、布尔、整数、浮点数类型。

#### Scenario: 字符串值
- **WHEN** 值为字符串
- **THEN** 系统用双引号包裹（如 "Alice"）

#### Scenario: 字符串转义
- **WHEN** 字符串包含双引号（如 'O"Reilly'）
- **THEN** 系统转义为 'name == "O\\"Reilly"'

#### Scenario: 布尔值
- **WHEN** 值为 True 或 False
- **THEN** 系统转换为小写 "true" 或 "false"

#### Scenario: 整数值
- **WHEN** 值为整数
- **THEN** 系统直接转为字符串（如 18）

#### Scenario: 浮点值
- **WHEN** 值为浮点数
- **THEN** 系统直接转为字符串（如 0.85）

#### Scenario: null 值不支持
- **WHEN** 值为 None
- **THEN** 系统抛出 ValueError 提示 "does not support null values"

#### Scenario: 不支持的类型
- **WHEN** 值为列表、dict 等复杂类型
- **THEN** 系统抛出 ValueError 提示 "Unsupported value type"

### Requirement: 错误处理

FilterConverter SHALL 提供清晰的错误提示。

#### Scenario: 过滤对象不是 dict
- **WHEN** 调用 to_milvus_expr("age >= 18")
- **THEN** 系统抛出 ValueError 提示 "Filter must be dict"

#### Scenario: 未知操作符
- **WHEN** 使用不支持的操作符（如 {"age": {"$regex": "\\d+"}}）
- **THEN** 系统抛出 ValueError 提示 "Unknown operator: $regex"

#### Scenario: 字段有多个操作符
- **WHEN** 调用 to_milvus_expr({"age": {"$gte": 18, "$lt": 60}})
- **THEN** 系统抛出 ValueError 提示 "exactly one operator"

#### Scenario: and/or 值不是列表
- **WHEN** 调用 to_milvus_expr({"$and": {"age": 18}})
- **THEN** 系统抛出 ValueError 提示 "requires a list"

#### Scenario: and/or 空列表
- **WHEN** 调用 to_milvus_expr({"$and": []})
- **THEN** 系统抛出 ValueError 提示 "at least one condition"

#### Scenario: not 值不是 dict
- **WHEN** 调用 to_milvus_expr({"$not": "deleted"})
- **THEN** 系统抛出 ValueError 提示 "requires a dict"

### Requirement: 操作符清单

FilterConverter SHALL 支持以下操作符清单。

#### Scenario: 支持的比较操作符
- **WHEN** 查询支持的操作符
- **THEN** 系统支持 $eq, $ne, $gt, $gte, $lt, $lte

#### Scenario: 支持的集合操作符
- **WHEN** 查询支持的操作符
- **THEN** 系统支持 $in, $nin

#### Scenario: 支持的逻辑操作符
- **WHEN** 查询支持的操作符
- **THEN** 系统支持 $and, $or, $not

### Requirement: MongoDB 风格语法

FilterConverter SHALL 遵循 MongoDB 查询语法风格。

#### Scenario: 简洁的简单查询
- **WHEN** 简单相等查询
- **THEN** 可以省略 $eq 操作符，直接写值

#### Scenario: 一致的操作符前缀
- **WHEN** 使用任何操作符
- **THEN** 操作符以 $ 开头

#### Scenario: 字段和操作符清晰分离
- **WHEN** 使用操作符
- **THEN** 格式为 {"field": {"$op": value}}
