// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract Audit {
    struct Event {
        bytes32 hash;
        address actor;
        uint256 timestamp;
        uint8 eventType; // 1 = issue/check, 2 = revoke
        string note;
    }

    Event[] public events;
    mapping(bytes32 => uint256[]) public eventsByHash;

    event Recorded(bytes32 indexed hash, address indexed actor, uint256 timestamp, uint8 eventType, string note);

    function record(bytes32 _hash, uint8 _eventType, string calldata _note) external {
        events.push(Event(_hash, msg.sender, block.timestamp, _eventType, _note));
        eventsByHash[_hash].push(events.length - 1);
        emit Recorded(_hash, msg.sender, block.timestamp, _eventType, _note);
    }

    function getEventsCount() external view returns (uint256) {
        return events.length;
    }

    function getEventIndexes(bytes32 _hash) external view returns (uint256[] memory) {
        return eventsByHash[_hash];
    }

    function getEvent(uint256 idx) external view returns (bytes32, address, uint256, uint8, string memory) {
        Event storage e = events[idx];
        return (e.hash, e.actor, e.timestamp, e.eventType, e.note);
    }
}
