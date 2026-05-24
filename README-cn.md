# D2R 多账号启动器

用于在本机管理并启动多个《暗黑破坏神 II：重制版》账号。

## 基本使用

1. 运行 `D2R-Multi-Accounts.exe`，按提示允许管理员权限。
2. 在 `Global` 区域设置：
   - `D2RGamePath`：选择 `D2R.exe`
   - `HandleExePath`：选择 `handle64.exe`
   - `DefaultServer`：默认服务器，当前版本默认 `China`
3. 点击 `Add Account` 添加账号。
4. 填写账号信息：
   - `DisplayName`：显示名，也会用于窗口标题
   - `Username`：战网账号邮箱
   - `Password`：密码
   - `Server`：服务器，如 `China`、`US`、`EU`、`Asia`
   - `WindowMode`：建议使用 `Windowed`
   - `ModValue`：可选 MOD 名称
   - `modeTxt`：可选额外 MOD 参数，例如 `-txt -enablerespec`；留空则不追加
5. 点击 `Save Settings` 保存配置。
6. 点击单行 `Launch` 启动单个账号，或点击 `Launch All` 启动全部账号。

## 分组使用

分组可以把几个账号放在一起，一键启动指定组合。

1. 先添加并保存账号。
2. 点击 `Add Group` 新建分组。
3. 填写分组名。
4. 点击 `Select...` 选择要加入该分组的账号。
5. 点击 `Save Settings` 保存。
6. 点击分组行里的 `Launch`，只启动该分组内的账号。

## 常用按钮

- `Launch`：启动当前账号。
- `Launch All`：启动所有账号。
- `Close Handles`：清理 D2R 多开句柄。
- `Close All Instances`：强制关闭所有正在运行的 D2R。
- `Load Settings`：重新读取配置。
- `Save Settings`：保存当前配置。

## 注意

- 账号和密码会保存在本地 `config.ini`，不要分享这个文件。
- `handle64.exe` 请从微软 Sysinternals 官方页面下载。
- 本工具只用于本机启动和窗口管理，不是脚本、机器人或游戏辅助。
