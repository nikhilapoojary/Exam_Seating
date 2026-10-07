import os

file_path = 'c:/Exam_Seating/backend/allocation_logic.py'
with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = -1
end_idx = -1

for i, line in enumerate(lines):
    if "for block in room_data[\"blocks\"]:" in line:
        start_idx = i
        break

for i in range(start_idx, len(lines)):
    if "remaining = sum(len(lst) for lst in students_by_group.values())" in lines[i]:
        end_idx = i
        break

new_logic = """        for block in room_data["blocks"]:
            if sum(len(lst) for lst in students_by_group.values()) == 0:
                break
                
            max_spb = max(len(bench) for bench in block)
            # Reset active groups for each physical block of benches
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
                
                # Hard rule: NEVER sit next to the same exam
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
                    is_diff_class = 1 if g not in active_g else 0
                    
                    active_sems = [ag[0] for ag in active_g]
                    is_diff_sem = 1 if g[0] not in active_sems else 0
                    
                    return (is_diff_exam, is_diff_adjacent_sem, is_diff_class, is_diff_sem, len(st_list), hash(str(g) + str(session_seed)))

                best_group = max(valid_groups.keys(), key=sort_key)
                
                if not mix_sems and room_sem is None:
                    room_sem = best_group[0]
                    
                return best_group

            for bench in block:
                for p in range(len(bench)):
                    seat = bench[p]
                    
                    # If it was EMPTY, we should try AGAIN for the next bench!
                    if active_groups[p] in (None, "EMPTY") or len(students_by_group.get(active_groups[p], [])) == 0:
                        active_groups[p] = get_next_best_group(p)
                        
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

"""

new_lines = lines[:start_idx] + [new_logic] + lines[end_idx:]

with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Patched allocation_logic.py successfully.")
