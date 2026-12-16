# 03 — Edge Paper Arena / ARM64 模拟交易与监控

从原 RK3588 多容器模拟交易与 SQLite 排行榜提炼。包括离线监控演示、日线与 4h 突破两个基础策略、独立模拟账户配置和容器部署参考。不会默认启动任何机器人或连接你的板卡。

```sh
cd 03-edge-paper-arena
python -m unittest -v
python monitor.py --demo --out outputs/status.json
```

上述命令只创建合成数据库并读取它。真实钱包估值缺失时输出 `null`；已结交易净值及回撤不能当作包含浮盈亏的账户净值。也可使用 `--db-dir` 指向现有 Freqtrade 数据库目录（仅只读访问，所有账户须有相同初始本金）。

## 可选：ARM64 Linux 模拟部署（不在 CI 自动启动）

安装 Docker 与 Compose，确认镜像兼容 ARM64，且本机网络可以获取 Binance 公开行情。镜像版本沿用原项目 `stable_freqai`，正式复现时请固定已验证的版本/摘要。

```sh
mkdir -p runtime
docker compose pull
# 使用容器用户身份修复目录权限（先查看容器用户 UID/GID）
docker compose run --rm --no-deps --entrypoint id daily-base
# 按上一条命令显示的实际 UID/GID 对 runtime 目录 chown
# 检查两个服务配置之后，才手动启动纯模拟交易：
docker compose config
docker compose up -d
docker compose logs --tail 30
python monitor.py --db-dir runtime --out outputs/status.json
# 完全停止模拟交易容器，保留 runtime 数据：
docker compose down
```

两组各 20 USDT，单笔 10 USDT，最多一笔，现货且无密钥，配置与命令双重指定 dry-run。两个 SQLite 文件分离。部署仍需实机网络、数据目录权限、交易所最小下单限制与 Freqtrade 版本验证。公开版保留基础策略；RF/LightGBM 实时接入、原网页认证、定时备份、自动重启未启用，防止将未经核实的预测信号接到在线交易。原七个账户已暂停，本模块不会自动恢复它们。

English: offline read-only monitoring plus optional paper-only Freqtrade Compose templates for ARM64. A synthetic SQLite fixture proves the monitor without Docker. Live market integration is not exercised by the offline test.
