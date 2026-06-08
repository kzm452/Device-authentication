# Blockchain-based IoT Device Authentication API

## 概要

このプロジェクトは、**ブロックチェーン上のスマートコントラクトを利用してIoTデバイスの登録・認証・関連付け・安全なデータ送信を行うFlask APIサーバ**です。

主な目的は、IoTデバイスの公開鍵やnonceをスマートコントラクトで管理し、署名検証とnonce更新によって、なりすましやリプレイ攻撃を防ぐことです。

## 主な機能

- IoTデバイスの登録
- デバイス公開鍵のスマートコントラクト保存
- nonceを用いたチャレンジレスポンス認証
- デバイス間の関連付け作成
- 関連付け済みデバイス間の通信許可確認
- ECDSA / Ed25519 / RSA署名検証
- ECDH + AES-EAXによるハイブリッド暗号化処理
- メッセージキューによる暗号化データの送受信
- Web3.pyを用いたEthereum / Geth系ネットワークとの連携

## ファイル構成

```text
.
├── main.py                 # Flask APIサーバ本体
├── contract_handler.py     # Web3接続とスマートコントラクト操作
├── crypto_utils.py         # 鍵生成・暗号化・署名検証などの暗号処理
├── config.json             # RPC URL、コントラクトアドレス、ABIパスの設定
├── .env                    # 送信用アカウントアドレスなどの環境変数
└── abi/
    └── ContractABI.json    # デプロイ済みスマートコントラクトのABI
```

> 添付ファイル名は `main(4).py`、`contract_handler(3).py`、`crypto_utils(4).py` になっていますが、コード内では `main.py` から `contract_handler` と `crypto_utils` をimportしています。実行時は以下のようにリネームしてください。

```bash
mv "main(4).py" main.py
mv "contract_handler(3).py" contract_handler.py
mv "crypto_utils(4).py" crypto_utils.py
```

## システム構成

```text
IoT Device
   |
   | 1. 公開鍵登録 / 署名付き認証 / 暗号化データ送信
   v
Flask API Server
   |
   | 2. Web3.pyでスマートコントラクト呼び出し
   v
Ethereum / Geth Network
   |
   | 3. デバイス情報・nonce・関連付け情報を管理
   v
Smart Contract
```

## 動作環境

- Python 3.10以上推奨
- Flask
- Web3.py
- PyCryptodome
- cryptography
- python-dotenv
- Geth または Ethereum互換ノード
- デプロイ済みスマートコントラクト
- コントラクトABI

## セットアップ

### 1. 依存ライブラリのインストール

```bash
pip install flask web3 pycryptodome cryptography python-dotenv
```

必要であれば `requirements.txt` を作成して、以下のように管理できます。

```text
flask
web3
pycryptodome
cryptography
python-dotenv
```

インストールは以下です。

```bash
pip install -r requirements.txt
```

### 2. `config.json` の作成

プロジェクトルートに `config.json` を作成します。

```json
{
  "geth_rpc_url": "http://127.0.0.1:8545",
  "contracts": [
    {
      "name": "DeviceRegistry",
      "address": "YOUR_DEPLOYED_CONTRACT_ADDRESS",
      "abi_path": "abi/DeviceRegistry.json"
    }
  ]
}
```

- `geth_rpc_url`: GethノードのRPC URL
- `address`: デプロイ済みスマートコントラクトのアドレス
- `abi_path`: コントラクトABIのパス

### 3. `.env` の作成

送信元として使用するEdge Serverのアドレスを指定します。

```env
EDGE_SERVER_ADDRESS=0xYourEdgeServerAddress
```

`.env` に `EDGE_SERVER_ADDRESS` がない場合、Geth側の `eth.accounts[0]` が使用されます。

## 注意点

このコードでは、トランザクション送信時に以下の前提があります。

- Gethノードに接続できること
- 使用するアカウントがGeth上でunlockされていること
- `chainId` は `1234` として固定されていること
- コントラクトアドレスとABIが正しく設定されていること
- PoA系ネットワークに対応するため、`ExtraDataToPOAMiddleware` を使用していること

`contract_handler.py` 内では以下のようにトランザクションが送信されます。

```python
tx_hash = fn_builder().transact({
    "from": self.edge_server_address,
    "gas": 800000,
    "chainId": 1234
})
```

別のネットワークを使う場合は、`chainId` を環境に合わせて変更してください。

## 起動方法

Gethノードとスマートコントラクトの準備ができた状態で、以下を実行します。

```bash
python main.py
```

正常に起動すると、Flaskサーバは以下で待ち受けます。

```text
http://0.0.0.0:8000
```

ローカルからアクセスする場合は以下です。

```text
http://127.0.0.1:8000
```

## API一覧

### 1. チャレンジ取得

デバイス認証用のチャレンジメッセージを取得します。

```http
GET /getChallenge?deviceId=<device_id>
```

#### 例

```bash
curl "http://127.0.0.1:8000/getChallenge?deviceId=device001"
```

#### レスポンス例

```json
{
  "deviceId": "device001",
  "challenge": "Authenticate by signing this message with nonce: 0"
}
```

---

### 2. デバイス情報取得

登録済みデバイスの情報を取得します。

```http
GET /getDevice?deviceId=<device_id>
```

#### 例

```bash
curl "http://127.0.0.1:8000/getDevice?deviceId=device001"
```

#### レスポンス例

```json
{
  "deviceId": "device001",
  "deviceIdHashHex": "0x...",
  "groupId": "groupA",
  "registeredAt": 1710000000,
  "registeredAtIso": "2024-03-09T00:00:00Z",
  "managingEdgeNode": "0x...",
  "nonce": 0,
  "pubKeyFormat": "PEM",
  "pubKeyPem": "-----BEGIN PUBLIC KEY-----...",
  "pubKeyHex": null
}
```

---

### 3. メッセージ取得

対象デバイス宛てにキューイングされたメッセージを取得します。取得後、キューは空になります。

```http
GET /pullMessages?deviceId=<device_id>
```

#### 例

```bash
curl "http://127.0.0.1:8000/pullMessages?deviceId=device002"
```

#### レスポンス例

```json
{
  "deviceId": "device002",
  "messages": []
}
```

---

### 4. デバイス登録

デバイスID、グループID、公開鍵PEMをスマートコントラクトに登録します。

```http
POST /registerDevice
```

#### リクエスト例

```bash
curl -X POST "http://127.0.0.1:8000/registerDevice" \
  -H "Content-Type: application/json" \
  -d '{
    "deviceId": "device001",
    "groupId": "groupA",
    "publicKeyPem": "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"
  }'
```

#### 必須フィールド

| フィールド | 説明 |
|---|---|
| `deviceId` | デバイス識別子 |
| `groupId` | デバイスが所属するグループID |
| `publicKeyPem` | デバイスの公開鍵PEM |

#### レスポンス例

```json
{
  "status": "success",
  "deviceId": "device001",
  "transactionHash": "0x...",
  "elapsedTime": "1.234s"
}
```

---

### 5. デバイス認証

デバイスがチャレンジに署名し、APIサーバがスマートコントラクト上の公開鍵を使って署名検証します。

```http
POST /authenticateDevice
```

#### リクエスト例

```bash
curl -X POST "http://127.0.0.1:8000/authenticateDevice" \
  -H "Content-Type: application/json" \
  -d '{
    "deviceId": "device001",
    "challenge": "Authenticate by signing this message with nonce: 0",
    "signature": "3045..."
  }'
```

#### 必須フィールド

| フィールド | 説明 |
|---|---|
| `deviceId` | 認証対象デバイスID |
| `challenge` | `/getChallenge` で取得した文字列 |
| `signature` | チャレンジに対する署名のhex文字列 |

#### レスポンス例

```json
{
  "status": "success",
  "message": "Authentication successful",
  "nonceUpdate": "async",
  "updateNonce": 1
}
```

署名検証に成功すると、nonceは非同期で更新されます。

---

### 6. デバイス間の関連付け作成

2つのデバイス間に通信許可関係を作成します。

```http
POST /createAssociation
```

#### リクエスト例

```bash
curl -X POST "http://127.0.0.1:8000/createAssociation" \
  -H "Content-Type: application/json" \
  -d '{
    "device1": "device001",
    "device2": "device002"
  }'
```

#### レスポンス例

```json
{
  "status": "success",
  "device1": "device001",
  "device2": "device002",
  "txHash": "0x..."
}
```

---

### 7. デバイス間の関連付け確認

2つのデバイス間に通信許可関係があるか確認します。

```http
POST /verifyAssociation
```

#### リクエスト例

```bash
curl -X POST "http://127.0.0.1:8000/verifyAssociation" \
  -H "Content-Type: application/json" \
  -d '{
    "device1": "device001",
    "device2": "device002"
  }'
```

#### レスポンス例

```json
{
  "status": "success",
  "device1": "device001",
  "device2": "device002",
  "associated": true
}
```

---

### 8. 暗号化データ送信

関連付け済みデバイス間で、署名付きの暗号化データを送信します。

```http
POST /sendData
```

#### リクエスト例

```bash
curl -X POST "http://127.0.0.1:8000/sendData" \
  -H "Content-Type: application/json" \
  -d '{
    "from": "device001",
    "to": "device002",
    "nonceCounter": 1,
    "epkPem": "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----",
    "nonce": "base64_nonce",
    "tag": "base64_tag",
    "ciphertext": "base64_ciphertext",
    "signature": "3045..."
  }'
```

#### 必須フィールド

| フィールド | 説明 |
|---|---|
| `from` | 送信元デバイスID |
| `to` | 送信先デバイスID |
| `nonceCounter` | リプレイ攻撃防止用nonce |
| `epkPem` | 一時公開鍵PEM |
| `nonce` | AES-EAXのnonce。Base64形式 |
| `tag` | AES-EAXの認証タグ。Base64形式 |
| `ciphertext` | 暗号文。Base64形式 |
| `signature` | ヘッダに対する署名。hex形式 |

#### 処理の流れ

1. 送信元と送信先の関連付けをスマートコントラクトで確認
2. `nonceCounter` をスマートコントラクトで検証・更新
3. `nonce`、`tag`、`ciphertext` がBase64形式であることを確認
4. 送信元デバイスの公開鍵をコントラクトから取得
5. 送信データのヘッダに対する署名を検証
6. 検証に成功した場合、送信先デバイスのメッセージキューに保存

#### レスポンス例

```json
{
  "status": "queued",
  "to": "device002",
  "queueSize": 1
}
```

## 暗号処理の概要

`crypto_utils.py` では、以下の暗号処理を提供しています。

### 鍵生成

```python
generate_ecc_keys()
```

P-256楕円曲線暗号の秘密鍵・公開鍵ペアを生成します。

### セッション鍵共有

```python
derive_session_key(private_key, peer_public_key)
```

ECDHにより共有秘密を計算し、SHA-256で16byteのAES鍵を導出します。

### ハイブリッド暗号化

```python
encrypt_hybrid(sender_private_key, receiver_public_key, data)
```

ECDHで導出したセッション鍵を用いて、AES-EAXでデータを暗号化します。

### 復号

```python
decrypt_hybrid(receiver_private_key, sender_public_key, nonce, tag, ciphertext)
```

AES-EAXで暗号文を復号し、認証タグを検証します。

### 署名

```python
sign_message(private_key, message)
```

SHA-256 + ECDSAでメッセージに署名します。

### 署名検証

```python
verify_signature_any(pub_or_pem, message, signature)
```

以下の形式に対応した署名検証を行います。

- ECDSA
- Ed25519
- RSA-PSS
- PyCryptodome形式の鍵
- cryptography形式の公開鍵
- PEM文字列

## スマートコントラクトに期待される関数

このAPIは、スマートコントラクト側に少なくとも以下の関数が存在することを前提としています。

```solidity
function addEdgeNode(address node) external;
function registerDevice(bytes32 deviceIdHash, bytes memory pubKeyBytes, string memory groupId) external;
function getDevice(bytes32 deviceIdHash) external view returns (...);
function createAssociation(bytes32 deviceA, bytes32 deviceB) external;
function verifyAssociation(bytes32 deviceA, bytes32 deviceB) external view returns (bool);
function verifyAndUpdateNonce(bytes32 deviceIdHash, uint256 newNonce) external;
function nonces(bytes32 deviceIdHash) external view returns (uint256);
function owner() external view returns (address);
```

実際の戻り値の型は、使用しているSolidityコントラクトの実装に合わせてください。

## セキュリティ上のポイント

このプロジェクトでは、以下のようなセキュリティ対策が意識されています。

### 1. デバイスIDのハッシュ化

APIでは、デバイスIDをそのままコントラクトへ渡すのではなく、以下のようにKeccak-256でハッシュ化しています。

```python
device_id_hash = Web3.keccak(text=device_id)
```

### 2. 公開鍵ベースの認証

デバイス登録時に公開鍵を保存し、認証時にはチャレンジに対する署名を検証します。

### 3. nonceによるリプレイ攻撃対策

認証やデータ送信では、nonceを更新することで同じ署名や同じ通信内容の再利用を防ぎます。

### 4. 関連付けベースのアクセス制御

`sendData` では、送信元と送信先のデバイスが事前に関連付けられていない場合、通信を拒否します。

### 5. 署名付き暗号化データ

暗号化データそのものだけでなく、送信元・送信先・nonce・暗号文などを含むヘッダに署名することで、改ざんを検出します。

## ベンチマーク用ログ

`contract_handler.py` の `verify_and_update_nonce_no_wait()` では、トランザクション送信時刻を以下の形式で出力します。

```text
[BENCH_T_SEND] tx=<transaction_hash> Ts=<timestamp>
```

このログは、認証時のnonce更新トランザクション送信タイミングを測定するために利用できます。

## エラー例

### コントラクト未設定

```json
{
  "error": "Smart contract not ready"
}
```

### 署名検証失敗

```json
{
  "error": "Invalid signature"
}
```

### 関連付けなし

```json
{
  "error": "Association not found"
}
```

### リプレイ攻撃またはnonce不正

```json
{
  "error": "Replay attack or invalid nonce"
}
```

## 今後の改善案

- `chainId` を `config.json` または `.env` で管理する
- トランザクション署名をGethのunlocked account依存から秘密鍵署名方式に変更する
- メッセージキューをインメモリではなくRedisやDBに保存する
- HTTPS化、APIキー、JWTなどを用いたAPIアクセス制御を追加する
- コントラクトABIとSolidityコードをREADMEに明記する
- Docker ComposeでGeth、Flask API、DBを一括起動できるようにする
- テストコードを追加する
- 評価用スクリプトを追加し、登録時間・認証時間・nonce更新時間を測定する

## ライセンス

研究・検証用のコードとして利用する場合は、所属研究室や提出先の方針に従ってください。
