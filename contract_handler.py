import json
import os
from pathlib import Path
import time

from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware  # ← 公式のやつを使う
from dotenv import load_dotenv


class ContractHandler:
    def __init__(self, config_path='config.json', env_path='.env'):
        base_dir = Path(__file__).resolve().parent

        # .env 読み込み
        load_dotenv(base_dir / env_path)

        # config.json 読み込み
        with open(base_dir / config_path, "r") as f:
            self.config = json.load(f)

        # web3 接続
        rpc_url = self.config["geth_rpc_url"]
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        if not self.w3.is_connected():
            raise RuntimeError(f"Failed to connect to geth at {rpc_url}")
        print(f"[ContractHandler] Connected to {rpc_url}")

        self.w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)

        # コントラクト読み込み
        self.contract = None
        contracts = self.config.get("contracts", [])
        if contracts:
            info = contracts[0]
            address = info.get("address")
            abi_path = info.get("abi_path")
            if address and "YOUR_DEPLOYED" not in address:
                with open(base_dir / abi_path, "r") as f:
                    abi = json.load(f)
                checksum_addr = Web3.to_checksum_address(address)
                self.contract = self.w3.eth.contract(address=checksum_addr, abi=abi)
                print(f"[ContractHandler] Loaded contract at {checksum_addr}")
            else:
                print("[ContractHandler] Contract address not set in config.json")

        # 送信に使うアドレス
        env_addr = os.getenv("EDGE_SERVER_ADDRESS")
        if env_addr:
            self.edge_server_address = Web3.to_checksum_address(env_addr)
            print(f"[ContractHandler] Using address from .env: {self.edge_server_address}")
        else:
            accts = self.w3.eth.accounts
            if not accts:
                raise RuntimeError("No accounts found on geth")
            self.edge_server_address = Web3.to_checksum_address(accts[0])
            print(f"[ContractHandler] Using geth account[0]: {self.edge_server_address}")

        print("[ContractHandler] NOTE: this expects the address to be UNLOCKED on geth.")

    # ---- tx送信後ブロック生成まで待つ ----
    def _send_tx(self, fn_builder):
        if not self.contract:
            raise RuntimeError("Contract not loaded")

        tx_hash = fn_builder().transact({
            "from": self.edge_server_address,
            "gas": 800000,
            "chainId": 1234
        })
        print(f"sent tx: {tx_hash.hex()}")
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        print("tx mined")
        return receipt

    # ---- tx 送るだけ ----
    def _send_tx_no_wait(self, fn_builder):
        if not self.contract:
            raise RuntimeError("Contract not loaded")

        # TOL:start
        t_send = time.time()

        tx_hash = fn_builder().transact({
            "from": self.edge_server_address,
            "gas": 800000,
            "chainId": 1234
        })

        # TOLlog:add
        print(f"[BENCH_T_SEND] tx={tx_hash.hex()} Ts={t_send:.6f}")

        print(f"sent tx (no wait): {tx_hash.hex()}")
        return tx_hash

    # ==== コントラクト呼出 ====

    def add_edge_node(self, node_address):
        return self._send_tx(lambda: self.contract.functions.addEdgeNode(node_address))

    def register_device(self, device_id_hash, pub_key_bytes, group_id):
        print(f"register_device: {device_id_hash.hex()}")
        return self._send_tx(
            lambda: self.contract.functions.registerDevice(device_id_hash, pub_key_bytes, group_id)
        )

    def get_device(self, device_id_hash):
        pubkey, groupid, registeredAt, managingEdgeNode = self.contract.functions.getDevice(device_id_hash).call()
        return {
            "pubkey": pubkey,
            "groupId": groupid,
            "registeredAt": registeredAt,
            "managingEdgeNode": managingEdgeNode
        }

    def create_association(self, device_id_hash_a, device_id_hash_b):
        return self._send_tx(
            lambda: self.contract.functions.createAssociation(device_id_hash_a, device_id_hash_b)
        )

    def verify_and_update_nonce(self, device_id_hash, new_nonce: int):
        return self._send_tx(
            lambda: self.contract.functions.verifyAndUpdateNonce(device_id_hash, int(new_nonce))
        )

    def verify_and_update_nonce_no_wait(self, device_id_hash, new_nonce: int):
        return self._send_tx_no_wait(
            lambda: self.contract.functions.verifyAndUpdateNonce(device_id_hash, int(new_nonce))
        )

    def verify_association(self, device_id_hash_a, device_id_hash_b):
        return self.contract.functions.verifyAssociation(device_id_hash_a, device_id_hash_b).call()


if __name__ == "__main__":
    h = ContractHandler()
    if h.contract:
        owner = h.contract.functions.owner().call()
        print("owner:", owner)