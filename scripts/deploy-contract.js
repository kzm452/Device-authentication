// Run from the Geth JavaScript console with:
//   loadScript("scripts/deploy-contract.js")
//
// This script is intended for a local/private research network.
// Never commit a real account password to a public repository.

var abi = [
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "initialOwner",
        "type": "address"
      }
    ],
    "stateMutability": "nonpayable",
    "type": "constructor"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "owner",
        "type": "address"
      }
    ],
    "name": "OwnableInvalidOwner",
    "type": "error"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "account",
        "type": "address"
      }
    ],
    "name": "OwnableUnauthorizedAccount",
    "type": "error"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "bytes32",
        "name": "deviceIdHashA",
        "type": "bytes32"
      },
      {
        "indexed": true,
        "internalType": "bytes32",
        "name": "deviceIdHashB",
        "type": "bytes32"
      }
    ],
    "name": "AssociationCreated",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "bytes32",
        "name": "deviceIdHash",
        "type": "bytes32"
      },
      {
        "indexed": true,
        "internalType": "address",
        "name": "managingEdgeNode",
        "type": "address"
      },
      {
        "indexed": false,
        "internalType": "string",
        "name": "groupId",
        "type": "string"
      }
    ],
    "name": "DeviceRegistered",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "address",
        "name": "nodeAddress",
        "type": "address"
      }
    ],
    "name": "EdgeNodeAdded",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "address",
        "name": "nodeAddress",
        "type": "address"
      }
    ],
    "name": "EdgeNodeRemoved",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "bytes32",
        "name": "deviceIdHash",
        "type": "bytes32"
      },
      {
        "indexed": false,
        "internalType": "uint256",
        "name": "newNonce",
        "type": "uint256"
      }
    ],
    "name": "NonceIncremented",
    "type": "event"
  },
  {
    "anonymous": false,
    "inputs": [
      {
        "indexed": true,
        "internalType": "address",
        "name": "previousOwner",
        "type": "address"
      },
      {
        "indexed": true,
        "internalType": "address",
        "name": "newOwner",
        "type": "address"
      }
    ],
    "name": "OwnershipTransferred",
    "type": "event"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "node",
        "type": "address"
      }
    ],
    "name": "addEdgeNode",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "",
        "type": "bytes32"
      },
      {
        "internalType": "bytes32",
        "name": "",
        "type": "bytes32"
      }
    ],
    "name": "associations",
    "outputs": [
      {
        "internalType": "bool",
        "name": "",
        "type": "bool"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "deviceIdHashA",
        "type": "bytes32"
      },
      {
        "internalType": "bytes32",
        "name": "deviceIdHashB",
        "type": "bytes32"
      }
    ],
    "name": "createAssociation",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "deviceIdHash",
        "type": "bytes32"
      }
    ],
    "name": "getDevice",
    "outputs": [
      {
        "internalType": "bytes",
        "name": "pubKey",
        "type": "bytes"
      },
      {
        "internalType": "string",
        "name": "groupId",
        "type": "string"
      },
      {
        "internalType": "uint256",
        "name": "registeredAt",
        "type": "uint256"
      },
      {
        "internalType": "address",
        "name": "managingEdgeNode",
        "type": "address"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "",
        "type": "address"
      }
    ],
    "name": "isEdgeNode",
    "outputs": [
      {
        "internalType": "bool",
        "name": "",
        "type": "bool"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "",
        "type": "bytes32"
      }
    ],
    "name": "nonces",
    "outputs": [
      {
        "internalType": "uint256",
        "name": "",
        "type": "uint256"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "owner",
    "outputs": [
      {
        "internalType": "address",
        "name": "",
        "type": "address"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "deviceIdHash",
        "type": "bytes32"
      },
      {
        "internalType": "bytes",
        "name": "pubKey",
        "type": "bytes"
      },
      {
        "internalType": "string",
        "name": "groupId",
        "type": "string"
      }
    ],
    "name": "registerDevice",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "node",
        "type": "address"
      }
    ],
    "name": "removeEdgeNode",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [],
    "name": "renounceOwnership",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "address",
        "name": "newOwner",
        "type": "address"
      }
    ],
    "name": "transferOwnership",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "deviceIdHash",
        "type": "bytes32"
      },
      {
        "internalType": "uint256",
        "name": "newNonce",
        "type": "uint256"
      }
    ],
    "name": "verifyAndUpdateNonce",
    "outputs": [
      {
        "internalType": "bool",
        "name": "",
        "type": "bool"
      }
    ],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      {
        "internalType": "bytes32",
        "name": "deviceIdHashA",
        "type": "bytes32"
      },
      {
        "internalType": "bytes32",
        "name": "deviceIdHashB",
        "type": "bytes32"
      }
    ],
    "name": "verifyAssociation",
    "outputs": [
      {
        "internalType": "bool",
        "name": "",
        "type": "bool"
      }
    ],
    "stateMutability": "view",
    "type": "function"
  }
];

var bytecode = "0x608060405234801561001057600080fd5b50604051610f2f380380610f2f83398101604081905261002f91610107565b806001600160a01b03811661005e57604051631e4fbdf760e01b81526000600482015260240160405180910390fd5b610067816100b7565b506001600160a01b038116600081815260026020526040808220805460ff19166001179055517f6dcb1660ca512f750e3966e7a4d28ba3594a6fb6290fb0ab421e208edabf419c9190a250610137565b600080546001600160a01b038381166001600160a01b0319831681178455604051919092169283917f8be0079c531659141344cd1fd0a4f28419497f9722a3daafe3b4186f6b6457e09190a35050565b60006020828403121561011957600080fd5b81516001600160a01b038116811461013057600080fd5b9392505050565b610de9806101466000396000f3fe608060405234801561001057600080fd5b50600436106100cf5760003560e01c80638da5cb5b1161008c578063e64e651b11610066578063e64e651b146101d9578063f26d49b7146101fc578063f2fde38b1461022a578063f547c62f1461023d57600080fd5b80638da5cb5b1461017d5780639e317f1214610198578063beb79f1f146101c657600080fd5b80631968e3bf146100d4578063234c83e2146100fc5780633de46044146101115780634fd733b31461013f5780636a7f745e14610152578063715018a614610175575b600080fd5b6100e76100e23660046109f2565b610250565b60405190151581526020015b60405180910390f35b61010f61010a366004610a14565b6103d0565b005b6100e761011f3660046109f2565b600360209081526000928352604080842090915290825290205460ff1681565b61010f61014d366004610a14565b610489565b610165610160366004610a44565b610546565b6040516100f39493929190610aa3565b61010f61071c565b6000546040516001600160a01b0390911681526020016100f3565b6101b86101a6366004610a44565b60046020526000908152604090205481565b6040519081526020016100f3565b61010f6101d4366004610b7a565b610730565b6100e76101e7366004610a14565b60026020526000908152604090205460ff1681565b6100e761020a3660046109f2565b600091825260036020908152604080842092845291905290205460ff1690565b61010f610238366004610a14565b610899565b61010f61024b3660046109f2565b6108d7565b3360009081526002602052604081205460ff166102885760405162461bcd60e51b815260040161027f90610c14565b60405180910390fd5b6000838152600160205260409020600301546001600160a01b03166102e25760405162461bcd60e51b815260206004820152601060248201526f11195d9a58d9481b9bdd08199bdd5b9960821b604482015260640161027f565b600083815260046020526040902054821161037a5760405162461bcd60e51b815260206004820152604c60248201527f5265706c61792061747461636b2064657465637465643a20726563656976656460448201527f206e6f6e6365206973206e6f742067726561746572207468616e20746865207360648201526b3a37b932b2103737b731b29760a11b608482015260a40161027f565b600083815260046020526040908190208390555183907f982da9471299b26fb85bb74da0f9ecbe415faaeb005e53f3c73f9de327b82ec0906103bf9085815260200190565b60405180910390a250600192915050565b6103d8610975565b6001600160a01b03811660009081526002602052604090205460ff166104405760405162461bcd60e51b815260206004820152601b60248201527f41646472657373206973206e6f7420616e2065646765206e6f64650000000000604482015260640161027f565b6001600160a01b038116600081815260026020526040808220805460ff19169055517f802943de504632e96ff57985e0b8425f0941291c12481c8d9746b69cd93c38809190a250565b610491610975565b6001600160a01b03811660009081526002602052604090205460ff16156104fa5760405162461bcd60e51b815260206004820152601f60248201527f4164647265737320697320616c726561647920616e2065646765206e6f646500604482015260640161027f565b6001600160a01b038116600081815260026020526040808220805460ff19166001179055517f6dcb1660ca512f750e3966e7a4d28ba3594a6fb6290fb0ab421e208edabf419c9190a250565b60608060008060006001600087815260200190815260200160002060405180608001604052908160008201805461057c90610c58565b80601f01602080910402602001604051908101604052809291908181526020018280546105a890610c58565b80156105f55780601f106105ca576101008083540402835291602001916105f5565b820191906000526020600020905b8154815290600101906020018083116105d857829003601f168201915b5050505050815260200160018201805461060e90610c58565b80601f016020809104026020016040519081016040528092919081815260200182805461063a90610c58565b80156106875780601f1061065c57610100808354040283529160200191610687565b820191906000526020600020905b81548152906001019060200180831161066a57829003601f168201915b5050509183525050600282015460208201526003909101546001600160a01b039081166040909201919091526060820151919250166106fb5760405162461bcd60e51b815260206004820152601060248201526f11195d9a58d9481b9bdd08199bdd5b9960821b604482015260640161027f565b80516020820151604083015160609093015191989097509195509350915050565b610724610975565b61072e60006109a2565b565b3360009081526002602052604090205460ff1661075f5760405162461bcd60e51b815260040161027f90610c14565b6000838152600160205260409020600301546001600160a01b0316156107c75760405162461bcd60e51b815260206004820152601960248201527f44657669636520616c7265616479207265676973746572656400000000000000604482015260640161027f565b60408051608081018252838152602080820184905242828401523360608301526000868152600190915291909120815181906108039082610ce1565b50602082015160018201906108189082610ce1565b506040828101516002830155606090920151600390910180546001600160a01b0319166001600160a01b03909216919091179055600084815260046020528181205551339084907f74747c2b921a830d02614cb59ab3906f077d27ad25f84dab131e6259d7734be39061088c908590610da0565b60405180910390a3505050565b6108a1610975565b6001600160a01b0381166108cb57604051631e4fbdf760e01b81526000600482015260240161027f565b6108d4816109a2565b50565b3360009081526002602052604090205460ff166109065760405162461bcd60e51b815260040161027f90610c14565b600082815260036020818152604080842085855282528084208054600160ff199182168117909255938352818520878652909252808420805490931690911790915551829184917f01ac001e9877a6dd8942189488930ef43982df37bca2e081ee5026ad171b11209190a35050565b6000546001600160a01b0316331461072e5760405163118cdaa760e01b815233600482015260240161027f565b600080546001600160a01b038381166001600160a01b0319831681178455604051919092169283917f8be0079c531659141344cd1fd0a4f28419497f9722a3daafe3b4186f6b6457e09190a35050565b60008060408385031215610a0557600080fd5b50508035926020909101359150565b600060208284031215610a2657600080fd5b81356001600160a01b0381168114610a3d57600080fd5b9392505050565b600060208284031215610a5657600080fd5b5035919050565b6000815180845260005b81811015610a8357602081850181015186830182015201610a67565b506000602082860101526020601f19601f83011685010191505092915050565b608081526000610ab66080830187610a5d565b8281036020840152610ac88187610a5d565b604084019590955250506001600160a01b039190911660609091015292915050565b634e487b7160e01b600052604160045260246000fd5b60008067ffffffffffffffff841115610b1b57610b1b610aea565b50604051601f19601f85018116603f0116810181811067ffffffffffffffff82111715610b4a57610b4a610aea565b604052838152905080828401851015610b6257600080fd5b83836020830137600060208583010152509392505050565b600080600060608486031215610b8f57600080fd5b83359250602084013567ffffffffffffffff811115610bad57600080fd5b8401601f81018613610bbe57600080fd5b610bcd86823560208401610b00565b925050604084013567ffffffffffffffff811115610bea57600080fd5b8401601f81018613610bfb57600080fd5b610c0a86823560208401610b00565b9150509250925092565b60208082526024908201527f43616c6c6572206973206e6f74206120726567697374657265642065646765206040820152636e6f646560e01b606082015260800190565b600181811c90821680610c6c57607f821691505b602082108103610c8c57634e487b7160e01b600052602260045260246000fd5b50919050565b601f821115610cdc57806000526020600020601f840160051c81016020851015610cb95750805b601f840160051c820191505b81811015610cd95760008155600101610cc5565b50505b505050565b815167ffffffffffffffff811115610cfb57610cfb610aea565b610d0f81610d098454610c58565b84610c92565b6020601f821160018114610d435760008315610d2b5750848201515b600019600385901b1c1916600184901b178455610cd9565b600084815260208120601f198516915b82811015610d735787850151825560209485019460019092019101610d53565b5084821015610d915786840151600019600387901b60f8161c191681555b50505050600190811b01905550565b602081526000610a3d6020830184610a5d56fea26469706673582212207804881d732d15d7744ae199a407e9464fa9f6ae7876a897e7d066f24a0ec9f664736f6c634300081e0033";

function deployContract() {
    console.log(">> Unlocking account...");
    var deployerAddress = eth.accounts[0];
    var password = "YOUR_GETH_ACCOUNT_PASSWORD";

    if (!deployerAddress) {
        console.error("No account found in eth.accounts[0].");
        return;
    }

    if (!personal.unlockAccount(deployerAddress, password, 300)) {
        console.error("Failed to unlock deployer account.");
        return;
    }

    console.log(">> Deploying DeviceRegistry contract...");
    var DeviceRegistry = eth.contract(abi);

    DeviceRegistry.new(
        deployerAddress,
        {
            from: deployerAddress,
            data: bytecode,
            gas: 8000000,
            maxFeePerGas: web3.toWei(2, "gwei"),
            maxPriorityFeePerGas: web3.toWei(1, "gwei")
        },
        function(err, contract) {
            if (err) {
                console.error("Error on deployment: " + err);
                return;
            }

            if (contract.address) {
                console.log("===============================================================");
                console.log("Contract successfully mined!");
                console.log("Contract Address: " + contract.address);
                console.log("===============================================================");
            } else {
                console.log("Contract deployment transaction sent. TX Hash: " + contract.transactionHash);
                console.log("Waiting for mining...");
            }
        }
    );
}

deployContract();
