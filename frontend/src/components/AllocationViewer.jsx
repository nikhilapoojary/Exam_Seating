import React from 'react';
import { Tabs } from 'antd';

const AllocationViewer = ({ classrooms, roomSeats, allocations, searchUsn = '' }) => {
  const uniqueBranches = Array.from(new Set(allocations.map(a => a.branch).filter(Boolean)));
  const colorsList = ['#1890ff', '#52c41a', '#fa8c16', '#722ed1', '#eb2f96'];
  const getBranchColor = (branch) => {
    if (!branch) return '#d9d9d9';
    const idx = uniqueBranches.indexOf(branch);
    if (idx !== -1) {
      return colorsList[idx % colorsList.length];
    }
    return '#d9d9d9';
  };

  const uniqueRooms = Array.from(
    new Map(
      allocations
        .filter(a => a.room_id)
        .map(a => [a.room_id, a.room_number || `Room ${a.room_id}`])
    )
  ).sort((a, b) => a[1].localeCompare(b[1], undefined, { numeric: true }));

  const renderColumnGroup = (roomConfig, type, startBench, count) => {
    const benches = [];
    const spb = roomConfig.seats_per_bench || 2;
    const isLab = roomConfig.room_number.toLowerCase().includes('lab');

    for (let i = 0; i < count; i++) {
      const benchNum = startBench + i;
      benches.push(
        <div key={benchNum} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
          <div style={{ width: 35, fontWeight: 'bold', fontSize: 12, color: '#8c8c8c', textAlign: 'right' }}>
            B{benchNum}
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            {Array.from({ length: spb }).map((_, idx) => {
              const seatPos = idx + 1;
              const seatAlloc = allocations.find(
                a => a.room_id === roomConfig.room_id &&
                  a.bench_number === benchNum &&
                  a.seat_position === seatPos
              );
              const usn = seatAlloc?.usn || '';
              const branch = seatAlloc?.branch || '';
              const subject = seatAlloc?.subject || '';
              const displayName = usn || '—';
              const isHighlighted = searchUsn && usn && usn.toUpperCase().includes(searchUsn);
              const bgColor = usn ? getBranchColor(branch) : '#f5f5f5';

              const seatDiv = (
                <div
                  key={seatPos}
                  style={{
                    width: 90,
                    height: 42,
                    border: isHighlighted ? '2px dashed #fadb14' : '1px solid #d9d9d9',
                    borderRadius: 6,
                    backgroundColor: isHighlighted ? '#fffb8f' : bgColor,
                    color: isHighlighted ? '#000000' : (usn ? '#ffffff' : '#bfbfbf'),
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'center',
                    alignItems: 'center',
                    boxShadow: usn ? '0 2px 4px rgba(0,0,0,0.1)' : 'none',
                    transition: 'all 0.3s',
                    cursor: 'default'
                  }}
                  title={usn ? `${usn} - ${seatAlloc?.student_name || ''} (${branch})` : 'Empty Seat'}
                >
                  {usn ? (
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', lineHeight: '1.2', width: '100%', padding: '0 2px' }}>
                      <span style={{ fontSize: '10.5px', fontWeight: 'bold', whiteSpace: 'nowrap', letterSpacing: '-0.2px' }}>{displayName}</span>
                      <span style={{ fontSize: '9px', opacity: 0.85, marginTop: 2, whiteSpace: 'nowrap' }}>{subject}</span>
                    </div>
                  ) : (
                    <span style={{ fontSize: '12px' }}>—</span>
                  )}
                </div>
              );

              if (isLab && idx < spb - 1) {
                  return (
                      <React.Fragment key={`frag-${seatPos}`}>
                          {seatDiv}
                          <div style={{
                            width: 90,
                            height: 42,
                            border: '1px dashed #e8e8e8',
                            borderRadius: 6,
                            backgroundColor: '#fafafa',
                            color: '#d9d9d9',
                            display: 'flex',
                            justifyContent: 'center',
                            alignItems: 'center'
                          }}>
                              <span style={{ fontSize: '12px' }}>—</span>
                          </div>
                      </React.Fragment>
                  );
              }

              if (spb === 2 && idx === 0) {
                return (
                  <React.Fragment key={`group-${seatPos}`}>
                    {seatDiv}
                    <div style={{
                      width: 90,
                      height: 42,
                      border: '1px dashed #e8e8e8',
                      borderRadius: 6,
                      backgroundColor: '#fafafa',
                      color: '#d9d9d9',
                      display: 'flex',
                      justifyContent: 'center',
                      alignItems: 'center'
                    }}>
                      <span style={{ fontSize: '12px' }}>—</span>
                    </div>
                  </React.Fragment>
                );
              }
              
              return seatDiv;
            })}
          </div>
        </div>
      );
    }

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        <div style={{ textAlign: 'center', fontWeight: 'bold', marginBottom: 16, fontSize: 14, color: '#262626', backgroundColor: '#fafafa', padding: '6px 12px', borderRadius: 4, border: '1px solid #f0f0f0' }}>
          {type === 'LEFT' && 'COLUMN 1 (Left)'}
          {type === 'MIDDLE' && 'COLUMN 2 (Middle)'}
          {type === 'RIGHT' && 'COLUMN 3 (Right)'}
        </div>
        {benches}
      </div>
    );
  };

  const renderRoomGrid = (roomId) => {
    const roomConfig = classrooms.find(c => c.room_id === parseInt(roomId, 10));
    if (!roomConfig) return null;

    const isLab = roomConfig.room_number.toLowerCase().includes('lab');
    const L = roomConfig.left_benches || 0;
    const M = roomConfig.middle_benches || 0;
    const R = isLab ? 0 : (roomConfig.right_benches || 0);

    return (
      <div style={{ display: 'flex', justifyContent: 'flex-start', gap: 40, padding: '24px 16px', overflowX: 'auto', backgroundColor: '#ffffff', borderRadius: 8, border: '1px solid #f0f0f0' }}>
        {renderColumnGroup(roomConfig, 'LEFT', 1, L)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'MIDDLE', L + 1, M)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'RIGHT', L + M + 1, R)}
      </div>
    );
  };

  if (!allocations || allocations.length === 0) {
    return <div style={{ padding: 24, textAlign: 'center' }}>No allocations to preview.</div>;
  }

  const studentAlloc = searchUsn ? allocations.find(a => a.usn && a.usn.toUpperCase().includes(searchUsn.toUpperCase())) : null;
  const initialRoomKey = (studentAlloc && studentAlloc.room_id)
    ? studentAlloc.room_id.toString()
    : (uniqueRooms[0] ? uniqueRooms[0][0].toString() : undefined);

  return (
    <Tabs type="card" defaultActiveKey={initialRoomKey}>
      {uniqueRooms.map(([roomId, roomNum]) => (
        <Tabs.TabPane tab={roomNum} key={roomId.toString()}>
          {renderRoomGrid(roomId)}
        </Tabs.TabPane>
      ))}
    </Tabs>
  );
};

export default AllocationViewer;
