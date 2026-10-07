from collections import defaultdict
from models import Classroom, Seat, SeatingAllocation, db

def compute_allocations(students_by_group, student_details, group_to_subject, session_str, mix_sems):
    classrooms = Classroom.query.order_by(Classroom.room_number).all()
    all_seats = Seat.query.order_by(Seat.bench_number, Seat.seat_position).all()
    seats_by_room = defaultdict(list)
    for seat in all_seats:
        seats_by_room[seat.room_id].append(seat)
        
    available_rooms = []
    
    for room in classrooms:
        seats = seats_by_room.get(room.room_id, [])
        seat_map = {(s.bench_number, s.seat_position): s for s in seats}
        
        L = room.left_benches or 0
        M = room.middle_benches or 0
        R = room.right_benches or 0
        spb = room.seats_per_bench or 2
        
        blocks = []
        for start, end in [(1, L), (L + 1, L + M), (L + M + 1, L + M + R)]:
            if start <= end:
                block = []
                for b in range(start, end + 1):
                    bench_seats = []
                    for pos in range(1, spb + 1):
                        seat = seat_map.get((b, pos))
                        if seat: bench_seats.append(seat)
                    if bench_seats: block.append(bench_seats)
                if block:
                    blocks.append(block)
        
        if blocks:
            is_lab = 'lab' in room.room_number.lower()
            available_rooms.append({"room_id": room.room_id, "blocks": blocks, "spb": spb, "is_lab": is_lab})

    session_seed = hash(session_str) if session_str else 0
    allocations_to_save = []
    student_to_seat = {}
    
    # Pre-sort all valid groups by USN
    for group_key in students_by_group:
        students_by_group[group_key].sort(key=lambda s: s.usn)
        
    for room_data in available_rooms:
        if sum(len(lst) for lst in students_by_group.values()) == 0:
            break
            
        room_sem = None # Lock for mix_sems=False
        
        # Calculate max_spb for the entire room to lock the class pattern
        max_spb = 1
        if room_data["blocks"]:
            max_spb = max(max((len(bench) for bench in block), default=1) for block in room_data["blocks"])
            
        room_preferred_classes = [None] * max_spb
            
        for block in room_data["blocks"]:
            if sum(len(lst) for lst in students_by_group.values()) == 0:
                break
                
            active_groups = [None] * max_spb
            active_groups = [None] * max_spb
            
            def get_next_best_group(col_idx):
                nonlocal room_sem
                valid_groups = {g: st_list for g, st_list in students_by_group.items() if len(st_list) > 0}
                if not valid_groups: return None
                
                if not mix_sems:
                    if room_sem is not None:
                        valid_groups = {g: st_list for g, st_list in valid_groups.items() if g[0] == room_sem}
                    if not valid_groups: return None

                active_g = [g for g in active_groups if g not in (None, "EMPTY")]
                
                # Get adjacent groups (left and right)
                adjacent_groups = []
                if col_idx > 0 and active_groups[col_idx - 1] not in (None, "EMPTY"):
                    adjacent_groups.append(active_groups[col_idx - 1])
                if col_idx < len(active_groups) - 1 and active_groups[col_idx + 1] not in (None, "EMPTY"):
                    adjacent_groups.append(active_groups[col_idx + 1])
                
                # Hard rule: NEVER sit next to the same exam (unless it's a lab where seats are far apart)
                must_leave_empty = False
                if not room_data.get("is_lab"):
                    must_leave_empty = True
                    for vg in valid_groups:
                        vg_subj = group_to_subject[vg]
                        safe = True
                        for ag in adjacent_groups:
                            ag_subj = group_to_subject[ag]
                            if isinstance(vg_subj, set) and isinstance(ag_subj, set):
                                if len(vg_subj.intersection(ag_subj)) > 0:
                                    safe = False
                                    break
                            else:
                                if vg_subj == ag_subj:
                                    safe = False
                                    break
                        if safe or not adjacent_groups:
                            must_leave_empty = False
                            break
                
                if must_leave_empty and adjacent_groups:
                    return "EMPTY"
                        
                # Priority sorting function
                def sort_key(g):
                    st_list = valid_groups[g]
                    subj = group_to_subject[g]
                    
                    # Calculate shared exams with adjacent seats
                    shared_exams = 0
                    adjacent_sems_count = 0
                    for ag in adjacent_groups:
                        ag_subj = group_to_subject[ag]
                        if isinstance(subj, set) and isinstance(ag_subj, set):
                            shared_exams += len(subj.intersection(ag_subj))
                        else:
                            if subj == ag_subj:
                                shared_exams += 1
                        if g[0] != ag[0]:
                            adjacent_sems_count += 1
                                
                    is_diff_exam = -shared_exams # Fewer shared exams is better
                    is_diff_adjacent_sem = adjacent_sems_count
                    
                    active_branches = [ag[1] for ag in active_g]
                    is_diff_branch = 1 if g[1] not in active_branches else 0
                    
                    active_sems = [ag[0] for ag in active_g]
                    is_diff_sem = 1 if g[0] not in active_sems else 0
                    
                    # Calculate total remaining students in this semester across all branches
                    total_sem_students = sum(len(lst) for grp, lst in valid_groups.items() if grp[0] == g[0])
                    
                    return (is_diff_exam, is_diff_branch, is_diff_adjacent_sem, is_diff_sem, total_sem_students, len(st_list), hash(str(g) + str(session_seed)))

                best_group = max(valid_groups.keys(), key=sort_key)
                
                if not mix_sems and room_sem is None:
                    room_sem = best_group[0]
                    
                return best_group

            for bench in block:
                for p in range(len(bench)):
                    seat = bench[p]
                    
                    pref = room_preferred_classes[p]
                    conflict = False
                    if pref is not None and len(students_by_group.get(pref, [])) > 0:
                        # Check conflict with left adjacent seat (p-1)
                        if p > 0 and active_groups[p-1] not in (None, "EMPTY"):
                            ag_subj = group_to_subject[active_groups[p-1]]
                            pref_subj = group_to_subject[pref]
                            if isinstance(pref_subj, set) and isinstance(ag_subj, set):
                                if len(pref_subj.intersection(ag_subj)) > 0:
                                    conflict = True
                            else:
                                if pref_subj == ag_subj:
                                    conflict = True
                                    
                    if pref is not None and not conflict and len(students_by_group.get(pref, [])) > 0:
                        active_groups[p] = pref
                    else:
                        best_group = get_next_best_group(p)
                        active_groups[p] = best_group
                        if best_group != "EMPTY":
                            room_preferred_classes[p] = best_group
                        
                    g = active_groups[p]
                    if g == "EMPTY":
                        continue
                        
                    if g is not None and len(students_by_group[g]) > 0:
                        student = students_by_group[g].pop(0)
                        student_to_seat[student.usn] = seat.seat_id
                        exam_id, _ = student_details.get(student.usn, (None, None))
                        
                        if exam_id is not None:
                            allocations_to_save.append(SeatingAllocation(
                                usn=student.usn,
                                seat_id=seat.seat_id,
                                exam_id=exam_id
                            ))

    remaining = sum(len(lst) for lst in students_by_group.values())
    if remaining > 0:
        return False, f"All remaining students have the same exam, causing middle seats to be left empty. {remaining} extra seats are required. You must add more rooms/benches or mix exams.", [], {}, remaining
        
    return True, f"Seating arrangement generated successfully.", allocations_to_save, student_to_seat, 0
