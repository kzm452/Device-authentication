# Blockchain-based IoT Device Authentication API

Ethereumのスマートコントラクトを利用し、IoTデバイスの**登録・認証・アクセス制御・暗号化通信**を行うFlask APIです。

卒業研究として、中央の認証サーバだけに依存せず、デバイスの公開鍵、nonce、通信許可関係をブロックチェーン上で管理する仕組みを設計・実装しました。

## Highlights

- デバイスIDのハッシュ、公開鍵、グループIDをEthereum上へ登録
- 署名付きチャレンジレスポンスによるデバイス認証
- スマートコントラクト上のnonce更新によるリプレイ攻撃対策
- デバイス間の関連付けに基づくアクセス制御
- エッジノードの追加・削除と権限管理
- ECDSA・Ed25519・RSA-PSSの署名検証
- ECDHとAES-EAXを組み合わせた暗号化通信
- FlaskとWeb3.pyによるGeth／Ethereum互換ネットワークとの連携

## Demo

### デバイス登録

デバイスID、グループID、公開鍵をAPIへ送信し、スマートコントラクトへ登録します。登録成功時には、Ethereumのトランザクションハッシュと処理時間を返します。

![デバイス登録の実行結果](docs/images/device-registration.png)

実行例では、`riot-device-1`の登録に成功し、処理時間は約`4.330秒`でした。

### デバイス認証

登録済みデバイスがnonceを含むチャレンジへ署名し、APIサーバがブロックチェーン上の公開鍵を使って署名を検証します。認証成功後はnonce更新トランザクションを送信し、同じ認証情報の再利用を防ぎます。

![デバイス認証の実行結果](docs/images/device-authentication.png)

実行例では、HTTPステータス`200`で認証に成功し、処理時間は約`3.926秒`でした。

## 背景と目的

IoT環境では、多数のデバイスについて「正規の機器であるか」「通信を許可された相手であるか」を安全に管理する必要があります。一方、認証情報を単一の管理サーバへ集約すると、そのサーバが障害点や攻撃対象になり得ます。

本プロジェクトでは、デバイスの公開鍵、nonce、デバイス間の関連付けをスマートコントラクトで管理し、次の脅威への対策を実装しました。

| 脅威 | 対策 |
|---|---|
| デバイスのなりすまし | 登録済み公開鍵による署名検証 |
| 認証情報の再利用 | nonceを用いたチャレンジレスポンス |
| 通信内容の改ざん | 署名検証とAES-EAXの認証タグ |
| 未許可デバイスとの通信 | スマートコントラクト上の関連付け確認 |
| 認証情報管理の集中 | Ethereum上での公開鍵・nonce管理 |

## システム構成

```mermaid
flowchart LR
    D1[IoT Device A] -->|登録・認証・データ送信| API[Flask API Server]
    D2[IoT Device B] -->|登録・受信| API
    API -->|Web3.py| GETH[Ethereum / Geth Node]
    GETH --> SC[DeviceRegistry Smart Contract]
    SC -->|公開鍵・nonce・関連付け| GETH
    API -->|暗号化メッセージ| Q[In-memory Message Queue]
```

### 認証フロー

```mermaid
sequenceDiagram
    participant D as IoT Device
    participant A as Flask API
    participant C as DeviceRegistry Contract

    D->>A: deviceIdを指定してチャレンジ要求
    A->>C: 現在のnonceを取得
    C-->>A: nonce
    A-->>D: nonceを含むチャレンジ
    D->>D: 秘密鍵でチャレンジへ署名
    D->>A: deviceId・challenge・signature
    A->>C: 登録済み公開鍵を取得
    C-->>A: 公開鍵
    A->>A: 署名を検証
    A-->>D: Authentication successful
    A->>C: verifyAndUpdateNonce
```

## スマートコントラクト

提供されたABIには、次の機能が含まれています。

| 種別 | 名前 | 概要 |
|---|---|---|
| Function | `registerDevice` | デバイスIDのハッシュ、公開鍵、グループIDを登録 |
| Function | `getDevice` | 公開鍵、グループID、登録時刻、管理エッジノードを取得 |
| Function | `verifyAndUpdateNonce` | nonceを検証して更新 |
| Function | `createAssociation` | 2台のデバイス間に関連付けを作成 |
| Function | `verifyAssociation` | デバイス間の関連付けを確認 |
| Function | `addEdgeNode` / `removeEdgeNode` | エッジノードの権限を管理 |
| Event | `DeviceRegistered` | デバイス登録時に発火 |
| Event | `NonceIncremented` | nonce更新時に発火 |
| Event | `AssociationCreated` | 関連付け作成時に発火 |

ABIは[`abi/DeviceRegistry.json`](abi/DeviceRegistry.json)に格納しています。

### 動作確認時のコントラクトアドレス

```text
0x6af795428e225cb9f334a985f10f3c708a037a40
```

> [!IMPORTANT]
> このアドレスは、動作確認に使用したGethネットワーク上のものです。別のローカルチェーン、プライベートチェーン、テストネットでは、再デプロイ後のアドレスへ置き換えてください。

## 技術スタック

| 分類 | 使用技術 |
|---|---|
| 言語 | Python 3 |
| API | Flask |
| ブロックチェーン連携 | Web3.py |
| ブロックチェーン | Ethereum / Geth |
| スマートコントラクト | EVM bytecode、ABI |
| 公開鍵暗号 | ECDSA、Ed25519、RSA-PSS |
| 鍵共有 | ECDH（P-256） |
| 共通鍵暗号 | AES-EAX |
| 暗号ライブラリ | PyCryptodome、cryptography |
| 設定管理 | python-dotenv、JSON |

## 実装上の工夫

### 1. nonceによるリプレイ攻撃対策

認証チャレンジへスマートコントラクト上のnonceを含め、認証成功後に値を更新します。過去に取得された署名を再送しても、現在のnonceと一致しないため認証できません。

### 2. 認証・認可・暗号化の分離

- **認証**：デバイスが秘密鍵を所有していることを署名で確認
- **認可**：デバイス間の関連付けをスマートコントラクトで確認
- **機密性・完全性**：ECDHで共有鍵を導出し、AES-EAXで暗号化・改ざん検出

それぞれの役割を分けることで、セキュリティ要件をコード上の処理へ明確に落とし込みました。

### 3. 複数の公開鍵形式への対応

PyCryptodomeと`cryptography`の両方を利用し、ECDSA、Ed25519、RSA-PSSおよびPEM形式の公開鍵を扱える署名検証処理を実装しています。

### 4. ブロックチェーン処理の分離

FlaskのAPI処理、Web3／スマートコントラクト操作、暗号処理を別ファイルへ分離しています。これにより、API、ブロックチェーン、暗号機能を個別に変更・検証しやすい構成にしました。

## ディレクトリ構成

```text
.
├── main.py                         # Flask API、認証・通信処理
├── contract_handler.py             # Web3接続、スマートコントラクト操作
├── crypto_utils.py                 # 鍵生成、署名、暗号化・復号
├── config.json                     # RPC URL、コントラクトアドレス、ABIパス
├── .env                            # トランザクション送信元アドレス
├── abi/
│   └── DeviceRegistry.json         # スマートコントラクトABI
├── scripts/
│   └── deploy-contract.js          # Gethコンソール用デプロイスクリプト
├── docs/
│   └── images/
│       ├── device-registration.png
│       └── device-authentication.png
└── README.md
```

> [!NOTE]
> 現時点で確認できるのはABI、コンパイル済みbytecode、デプロイスクリプトです。Solidityの元ソースコードは、このファイルから完全には復元できないため含めていません。

## セットアップ

### 1. リポジトリを取得

```bash
git clone https://github.com/kzm452/Device-authentication.git
cd Device-authentication
```

### 2. Python仮想環境を作成

```bash
python -m venv .venv
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. 依存ライブラリをインストール

```bash
pip install flask web3 pycryptodome cryptography python-dotenv
```

### 4. コントラクトをデプロイ

GethのJavaScriptコンソールで、デプロイスクリプトを読み込みます。

```javascript
loadScript("scripts/deploy-contract.js")
```

実行前に、`scripts/deploy-contract.js`内の次の値を自分の環境に合わせて変更してください。

```javascript
var password = "YOUR_GETH_ACCOUNT_PASSWORD";
```

> [!WARNING]
> 実際のパスワードをGitHubへコミットしないでください。公開運用では、アカウントを長時間アンロックする方式ではなく、安全な署名・鍵管理方式を利用してください。

デプロイ完了後に表示されたコントラクトアドレスを`config.json`へ設定します。

### 5. `config.json`を作成

```json
{
  "geth_rpc_url": "http://127.0.0.1:8545",
  "contracts": [
    {
      "name": "DeviceRegistry",
      "address": "0x6af795428e225cb9f334a985f10f3c708a037a40",
      "abi_path": "abi/DeviceRegistry.json"
    }
  ]
}
```

### 6. `.env`を作成

```dotenv
EDGE_SERVER_ADDRESS=0xYourEdgeServerAddress
```

### 7. APIサーバを起動

```bash
python main.py
```

デフォルトでは、次のアドレスで待ち受けます。

```text
http://0.0.0.0:8000
```

## API

| Method | Endpoint | 概要 |
|---|---|---|
| `GET` | `/getChallenge` | 認証用チャレンジを取得 |
| `GET` | `/getDevice` | 登録済みデバイス情報を取得 |
| `GET` | `/pullMessages` | キューに保存されたメッセージを取得 |
| `POST` | `/registerDevice` | デバイスの公開鍵を登録 |
| `POST` | `/authenticateDevice` | 署名付きチャレンジで認証 |
| `POST` | `/createAssociation` | デバイス間の通信許可関係を作成 |
| `POST` | `/verifyAssociation` | デバイス間の関連付けを確認 |
| `POST` | `/sendData` | 署名付き暗号化データを送信 |

### デバイス登録

```bash
curl -X POST "http://127.0.0.1:8000/registerDevice" \
  -H "Content-Type: application/json" \
  -d '{
    "deviceId": "riot-device-1",
    "groupId": "factory-A",
    "publicKeyPem": "-----BEGIN PUBLIC KEY-----\\n...\\n-----END PUBLIC KEY-----"
  }'
```

レスポンス例：

```json
{
  "status": "success",
  "deviceId": "riot-device-1",
  "transactionHash": "0x...",
  "elapsedTime": "4.330s"
}
```

### チャレンジ取得

```bash
curl "http://127.0.0.1:8000/getChallenge?deviceId=riot-device-1"
```

レスポンス例：

```json
{
  "deviceId": "riot-device-1",
  "challenge": "Authenticate by signing this message with nonce: 0"
}
```

### デバイス認証

```bash
curl -X POST "http://127.0.0.1:8000/authenticateDevice" \
  -H "Content-Type: application/json" \
  -d '{
    "deviceId": "riot-device-1",
    "challenge": "Authenticate by signing this message with nonce: 0",
    "signature": "SIGNATURE_HEX"
  }'
```

レスポンス例：

```json
{
  "status": "success",
  "message": "Authentication successful",
  "nonceUpdate": "async",
  "updateNonce": 1
}
```

## 今後の改善

- Solidityの元ソースコードを整理して公開
- `requirements.txt`による依存関係の固定
- Docker ComposeによるGeth・APIの一括起動
- Redisまたはデータベースを用いたメッセージ永続化
- 単体テスト・統合テスト・CIの追加
- HTTPS、JWT、APIキーなどAPI層のアクセス制御
- 登録・認証・nonce更新の性能評価の自動化

## 注意事項

本プロジェクトは研究・検証用のプロトタイプです。実運用では、秘密鍵管理、HTTPS、入力値検証、レート制限、永続ストレージ、監査ログ、障害時の復旧設計などを追加する必要があります。
