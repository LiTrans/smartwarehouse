import copy
import math
import sys
import os
import datetime
import csv
from operator import itemgetter

# from utils.utils import Working as Wokring
import utils.astar as astar
from utils.utils import Direction as Dir
from utils.settings import SuperParas as SuperPara

sys.path.append(os.path.dirname(__file__))

class Explorer:
    def __init__(self, layout, veh_name="veh1", icon_name="veh1"):
        self.layout = layout
        """--------------init attributes--------------"""
        """work time """
        # 从储位取货架,在拣货台放货架,在储位放货架 {"GET": 5, "PUT": 5, "RET": 5}
        # self.Working_Time = {0: 5, 1: 5, 2: 5}
        self.Working = False
        # self.working_type = ""
        # self.time_counting = 0 ### actually not used
        """basic information"""
        self.dir = Dir()
        # self.working_manager = Wokring()
        self.action_str = self.dir.value_str[1]
        self.action_list = []
        self.current_place = [1, 1]
        self.target_position = [1, 1]
        # self.last_place = [1, 1] ### actually not used in code
        self.task_order = [] ### change from [self.task_order = 0] to [self.task_order = []]
        self.task_stage = 0
        self.running_state = "Start"
        self.loaded = 0 ### change from [self.loaded = False] to [self.loaded = 4] to load more than one goods per turn
        self.load_capacity = 4 ### max capacity for one vehicle. a vehicle can load this number of goods before goes to picking station
        self.explorer_name = veh_name
        self.icon_path = self.get_icon()
        self.has_created = False
        self.all_assigned = False
        """"special parameters"""
        self.always_loaded = SuperPara.Explorer_Always_Loaded
        self.always_empty = SuperPara.Explorer_Always_Empty
        self.action_distribution = [0, 0, 0, 0, 0]  # up, right, down, left, stop
        """"init"""
        self.init()
        ### veh log file
        self.veh_log_filename = ""
        self.veh_log_filepath = ""
        self.veh_log_init()

    def init(self):
        # self.last_place = [1, 1] ### actually not used in code
        self.current_place = [1, 1]
        # self.task_order = 0
        self.task_stage = 0
        self.running_state = "Start"
        self.loaded = 0
        self.has_created = False
        self.all_assigned = False
        self.action_list = []

        self.Working = False
        # self.working_type = 0
        # self.time_counting = 0 ### actually not used

    def veh_log_init(self):
        ### add variable for save time, cost, and other info in each round
        self.veh_log_filename = "veh_log_" + str(datetime.datetime.now().year) + "_" + \
                                             str(datetime.datetime.now().month) + "_" + \
                                             str(datetime.datetime.now().day) + "_" + \
                                             str(datetime.datetime.now().hour) + "_" + \
                                             str(datetime.datetime.now().minute) + "_" + \
                                             str(datetime.datetime.now().second) + ".csv"
        ### initialise log file
        self.veh_log_filepath = os.path.join(os.path.split(os.path.abspath(__file__))[0], self.veh_log_filename)
        if os.path.exists(self.veh_log_filepath):  ### file already exist. remove current file then create a new one
            with open(self.veh_log_filepath, mode="w", encoding='utf-8', newline='') as csvfile:
                csvfile.truncate()
        ### write file header
        veh_logfile = open(self.veh_log_filepath, mode="a", encoding='utf-8', newline='')
        writer = csv.writer(veh_logfile)
        writer.writerow(["datetime", "current vehicle", "current stage", "current running time"])
        veh_logfile.close()

    def get_icon(self):
        icon_path = "multiAGVscene/icons/" + str(self.explorer_name) + "_" + str(1 if self.task_stage == 0 else 2) + ".png"
        # icon_path = "multiAGVscene/icons/" + str(self.explorer_name) + "_" + str(self.task_stage + 1) + ".png"
        return icon_path

    def create_explorer(self):
        self.has_created = True
        ### since in expert mode the game would run dozens of rounds
        ### clear task_order from previous round to avoid index out of range or overflow
        self.task_order.clear()
        self.get_task()

    def get_task(self, current_time=0):
        """"has veh created"""
        if not self.has_created:
            # veh entity has not been build
            return

        """judge if has unassigned tasks"""
        if len(self.layout.task_list) == len(self.layout.task_arrangement[0]) and self.task_stage == 0:
            self.all_assigned = True  # 所有任务已经分配
            # 判断任务是否全部完成
            if len(self.layout.task_list) == sum(self.layout.task_arrangement[2]):
                self.layout.task_finished = True
                self.running_state = "AllTaskFinished"
            return

        """"assign task"""
        if self.task_stage == 0: ### veh arriving picking station. last capacity task finish time.
            # 获取任务编号，将以分配的任务进行添加
            while self.loaded < self.load_capacity:
                self.task_order.append(len(self.layout.task_arrangement[0]))
                self.layout.task_arrangement[0].append(self.task_order[self.loaded])
                self.layout.task_arrangement[1].append(self.explorer_name)
                self.layout.task_arrangement[2].append(0)

                self.loaded = self.loaded + 1
                if len(self.layout.task_list) == len(self.layout.task_arrangement[0]):
                    break
            self.sort_veh_task(self.current_place, self.task_stage, self.task_order, self.layout.task_list)
            i = 0
            while i < self.loaded:
                self.layout.change_layout(self.layout.task_list[self.task_order[i]][0] - 1,
                                          self.layout.task_list[self.task_order[i]][1] - 1, 1.3)
                i = i + 1
            self.target_position = [self.layout.task_list[self.task_order[0]][0],
                                    self.layout.task_list[self.task_order[0]][1]]
        elif self.task_stage < self.loaded: ### elif self.task_stage == 1:
            self.sort_veh_task(self.current_place, self.task_stage, self.task_order, self.layout.task_list)
            self.target_position = [self.layout.task_list[self.task_order[self.task_stage]][0],
                                    self.layout.task_list[self.task_order[self.task_stage]][1]]
        else:
            self.target_position = [self.layout.task_list[self.task_order[self.task_stage - 1]][2],
                                    self.layout.task_list[self.task_order[self.task_stage - 1]][3]]
        # elif self.task_stage == 2: ### modified task execution needs no stage 3
        #     self.target_position = [self.layout.task_list[self.task_order][0],
        #                             self.layout.task_list[self.task_order][1]]
        # self.load_condition(self.task_stage)
        ### log vehicle time info. empty time, each storage station/picking station arrive time
        veh_logfile = open(self.veh_log_filepath, mode="a+", encoding='utf-8', newline='')
        writer = csv.writer(veh_logfile)
        date_time = str(datetime.datetime.now().year) + "-" + \
                    str(datetime.datetime.now().month) + "-" + \
                    str(datetime.datetime.now().day) + "-" + \
                    str(datetime.datetime.now().hour) + "-" + \
                    str(datetime.datetime.now().minute) + "-" + \
                    str(datetime.datetime.now().second)
        writer.writerow([date_time, self.explorer_name, self.task_stage, current_time])
        veh_logfile.close()

    def assign_task_time(self, task_list, task_pos, task_time_sel, time_now):
        task_list_old = list()
        task_list_new = []
        for task in task_list:
            task_l = list(copy.deepcopy(task))
            task_list_old.append(task_l)
        match task_time_sel:
            case "picktime":
                task_list_old[task_pos][8] = time_now
            case "fintime":
                task_list_old[task_pos][9] = time_now
        for task in task_list_old:
            task_n = tuple(copy.deepcopy(task))
            task_list_new.append(task_n)
        return task_list_new

    # def load_condition(self, task_stage):
        # change by parameter
        # if self.always_loaded:
        #     self.loaded = 9999 ### maximum capacity
        #     return
        # if self.always_empty:
        #     self.loaded = 0
        #     return
        # change by task_stage
        # if task_stage == 0:
        #     self.loaded = 0
        # elif task_stage == 1:
        #     self.loaded = True
        # elif task_stage == 2: ### modified task execution needs no stage 3
        #     self.loaded = True

    def sort_veh_task(self, veh_current_place, veh_task_next, veh_task_list, all_task_list):
        dist = [] ### task number, task distance, task priority, task ddl
        task_partial_sorted = []
        valid_path = []

        i = veh_task_next
        while i < len(veh_task_list):
            valid_path.clear()
            valid_path = self.create_valid_matrix(None)
            valid_path[all_task_list[veh_task_list[i]][1] - 1][all_task_list[veh_task_list[i]][0] - 1] = 1
            path_founder = astar.FindPathAstar(valid_path,
                                               (veh_current_place[0] - 1, veh_current_place[1] - 1),
                                               (all_task_list[veh_task_list[i]][0] - 1, all_task_list[veh_task_list[i]][1] - 1))
            find_target, path_list, path_map, action_list = path_founder.run_astar_method()
            j = len(action_list)
            # j = math.sqrt((veh_current_place[0] - all_task_list[veh_task_list[i]][0]) ** 2 + (veh_current_place[1] - all_task_list[veh_task_list[i]][1]) ** 2)
            dist.append((i, ) + (j, ) + (all_task_list[veh_task_list[i]][4],) + (all_task_list[veh_task_list[i]][5],))
            i = i + 1
        list.sort(dist, key=itemgetter(1, 2, 3)) ### sort according to task distance, priority and ddl
        i = 0
        while i < (len(veh_task_list) - veh_task_next):
            task_partial_sorted.append(all_task_list[veh_task_list[dist[i][0]]])
            i = i + 1
        i = veh_task_next
        j = 0
        while i < len(veh_task_list):
        # for i in veh_task_list:
            all_task_list[veh_task_list[i]] = task_partial_sorted[j]
            i = i + 1
            j = j + 1

    def action_format(self, input_action):
        """transfer action format to int"""
        if isinstance(input_action, str):
            action_value = self.dir.action_str_value(input_action)
        else:
            action_value = input_action
        action_str = self.dir.action_value_str(action_value)
        return action_value, action_str

    # def action_logical(self, action_value):
    #     action_value_dict = {0: [0, -1], 1: [1, 0], 2: [0, 1], 3: [-1, 0], 4: [0, 0]}
    #     return action_value_dict[action_value]

    def execute_action(self, input_action, all_info=[], explorer_group=None, current_time=0):
        """"basic info and manipulation"""
        self.action_distribution = [0, 0, 0, 0, 0]
        self.action_distribution[self.dir.action_str_value(input_action)] = 1
        action_value, self.action_str = self.action_format(input_action)
        action_value_dict = {0: [0, -1], 1: [1, 0], 2: [0, 1], 3: [-1, 0], 4: [0, 0]}
        # action_result = self.action_logical(action_value)
        action_result = action_value_dict[action_value]
        """check action, and get reward, is_end"""
        current_place = [0, 0]  # (x,y)
        current_place[0] = self.current_place[0] + action_result[0]
        current_place[1] = self.current_place[1] + action_result[1]
        reward, is_end = self.check_action(all_info, current_place, explorer_group, current_time=current_time)  # all_info is a list including all vehs' info
        """execute action"""
        self.action_list.append(input_action)
        if is_end:
            pass
        else:
            self.current_place = copy.deepcopy(current_place)
        return reward, is_end

    def check_action(self, all_info, current_place, explorer_group, current_time=0):
        """Legitimacy test"""
        reward, is_end = 0, False
        self.running_state = "Normal"
        """out of boundary"""
        if current_place[0] < 1 or \
                current_place[1] < 1 or \
                current_place[0] > self.layout.scene_x_width or \
                current_place[1] > self.layout.scene_y_width:
            self.running_state = "illegal action"
            reward, is_end = -1, True
            print("out of boundary")
            return reward, is_end
        """"hit storage position or picking station """
        # hit storage position
        if (current_place[0], current_place[1]) in self.layout.storage_station_list and \
                self.loaded > 0 and current_place != self.target_position: ### modified loaded condition
                # self.loaded is True and current_place != self.target_position:
            self.running_state = "hit s_station"
            reward, is_end = -1, True
            print("hit s_station")
            return reward, is_end
        # hit picking position
        if (current_place[0], current_place[1]) in self.layout.picking_station_list and \
                current_place != self.target_position:  # no need to check load condition
            self.running_state = "hit p_station"
            reward, is_end = -1, True
            print("hit p_station")
            return reward, is_end
        """"hit other veh """
        for i in range(1, len(all_info)):  # the first position of info is layout
            one_veh = all_info[i]
            veh_name_, current_place_ = one_veh[0], one_veh[1]
            if veh_name_ == self.explorer_name:  # target_veh
                continue
            else:
                if current_place == current_place_:
                    reward, is_end = -1, True
                    print("hit other veh")
                    return reward, is_end
        """reach target place"""
        if current_place[0] == self.target_position[0] and current_place[1] == self.target_position[1]:
            self.Working = True
            # self.time_counting = 0 ### actually not used
            if (current_place[0], current_place[1]) in self.layout.storage_station_list:
                self.running_state = "Picking"
                # if self.task_stage == 0:
                #     self.running_state = "Lifting"
                    # self.working_type = self.working_manager.work_type_val_str[3]
                # else:
                #     self.running_state = "Downing"
                    # self.working_type = self.working_manager.work_type_val_str[4]
            if (current_place[0], current_place[1]) in self.layout.picking_station_list:
                self.running_state = "Dropping"
                # self.working_type = self.working_manager.work_type_val_str[5]
            reward, is_end = 1, False
            self.continue_working(current_time=current_time)
            return reward, is_end
        """normal action"""
        if SuperPara.Sparse_Reward:
            reward = self.rectify_reward(explorer_group, current_place)
        return reward, is_end

    def rectify_reward(self, explorer_group, current_place): # reward for explorer
        path_founder = astar.FindPathAstar(self.create_valid_matrix(explorer_group),
                                           (self.current_place[0] - 1, self.current_place[1] - 1),
                                           (self.target_position[0] - 1, self.target_position[1] - 1))
        find_target, path_list, path_map, action_list = path_founder.run_astar_method()
        path_length_last = len(action_list)
        path_founder = astar.FindPathAstar(self.create_valid_matrix(explorer_group),
                                           (current_place[0] - 1, current_place[1] - 1),
                                           (self.target_position[0] - 1, self.target_position[1] - 1))
        find_target, path_list, path_map, action_list = path_founder.run_astar_method()
        path_length_new = len(action_list)
        # print(self.current_place)
        # print(current_place)
        # print(self.target_position)

        reward = 0
        """根据位移前后的相对位置判断奖励值"""
        if path_length_last == path_length_new:
            reward = 0
        elif path_length_last > path_length_new:
            reward = 0.001
        elif path_length_last < path_length_new:
            reward = -0.002
        """根据距离目标位置的A*距离判断奖励值——分段距离"""
        # if path_length_new <= 5:
        #     reward = 0.005
        # # elif path_length_last > 5 and path_length_new <= 10:
        # #     reward = 0.002
        # elif path_length_last > 5 and path_length_new <= 10:
        #     reward = 0.001
        # elif path_length_last > 15:
        #     reward = 0
        """根据距离目标位置的A*距离判断奖励值——曲线距离"""
        max_length = len(self.layout.layout_original)+len(self.layout.layout_original[0])
        max_length = 0.5*max_length  # max_length会影响奖励值的差异
        reward1 = 0.001*(max_length-path_length_new)/max_length

        # reward = reward + reward1
        reward = reward1
        return reward

    def continue_working(self, current_time=0):
        self.task_stage = self.task_stage + 1
        if self.task_stage <= self.loaded:
            self.layout.change_layout(self.layout.task_list[self.task_order[self.task_stage - 1]][0] - 1,
                                      self.layout.task_list[self.task_order[self.task_stage - 1]][1] - 1, 1)
            self.layout.task_arrangement[2][self.task_order[self.task_stage - 1]] = 1
            self.layout.task_list = self.assign_task_time(self.layout.task_list, self.task_order[self.task_stage - 1],
                                                          "picktime", current_time) ### record goods picking time
        # if self.task_stage == 3:
        #     self.layout.change_layout(self.layout.task_list[self.task_order][0] - 1,
        #                               self.layout.task_list[self.task_order][1] - 1, 1.8)
        if self.task_stage == self.loaded + 1:
            # self.layout.change_layout(self.layout.task_list[self.task_order[self.task_stage - 1]][0] - 1,
            #                           self.layout.task_list[self.task_order[self.task_stage - 1]][1] - 1, 1)
            # self.layout.task_arrangement[2][self.task_order[self.task_stage - 1]] = 1
            self.task_stage = 0
            for i in range(len(self.task_order)):
                self.layout.task_list = self.assign_task_time(self.layout.task_list, self.task_order[i],
                                                              "fintime", current_time)  ### record goods finish time
            self.task_order.clear() ### clear task_order list if reaches picking station
            self.loaded = 0
        self.icon_path = self.get_icon()
        self.get_task(current_time=current_time)

    def create_valid_matrix(self, explorer_group): ### generate valid cells for going through
        valid_matrix, valid_matrix_one, value = [], [], 0
        for j in range(len(self.layout.layout_original)):
            for i in range(len(self.layout.layout_original[0])):
                cell_value = self.layout.layout_original[j][i]
                if cell_value == 0: ### empty cell
                    value = 1
                elif cell_value == 1: ### 1: storage station
                    value = 0 # 目标储位依然允许到达 ### explorer can only pass on empty cells
                    # value = 0 if self.loaded else 1  # 目标储位依然允许到达
                elif cell_value == 2: ### 2: picking station ### picking station can always be reached ### to fix [hit s_station] issue
                    value = 0 #############################################
                    # value = 0
                if self.target_position[0] - 1 == i and self.target_position[1] - 1 == j:
                    value = 1
                valid_matrix_one.append(value)
            valid_matrix.append(valid_matrix_one)
            valid_matrix_one = []
        # adjust according to the position of other AGV
        if explorer_group is not None:
            if len(explorer_group) > 1:
                for explorer in explorer_group:
                    valid_matrix[explorer.current_place[1] - 1][explorer.current_place[0] - 1] = 0
            # valid_matrix[self.current_place[1]-1][self.current_place[0]-1] = 0
        # print("valid_matrix", valid_matrix)
        return valid_matrix

    def find_path_astar(self, explorer_group=None):
        veh_in_ps = 0
        for explorer in explorer_group:
            if tuple(explorer.current_place) in self.layout.picking_station_list: ### in original code [explorer.current_place] type error so when one veh is in p_s others cannot find path
                veh_in_ps = veh_in_ps + 1
        if veh_in_ps > 0:
            path_founder = astar.FindPathAstar(self.create_valid_matrix(None),
                                               (self.current_place[0] - 1, self.current_place[1] - 1),
                                               (self.target_position[0] - 1, self.target_position[1] - 1))
        else:
            path_founder = astar.FindPathAstar(self.create_valid_matrix(explorer_group), ### controls if two veh can go through the same path
                                               (self.current_place[0] - 1, self.current_place[1] - 1),
                                               (self.target_position[0] - 1, self.target_position[1] - 1))
        find_target, path_list, path_map, action_list = path_founder.run_astar_method()
        # print("self.current_place", self.current_place)
        # print("self.target_position", self.target_position)
        # print("find_target", find_target)
        # print("path_list", path_list)
        # print("path_map", path_map)
        # print("action_list", action_list)
        if find_target == False or len(action_list) == 0:
            action_str = "STOP"
        else:
            action_str = action_list[0]
        # print(action_list)
        return action_str
