void main(void)
{
    unsigned char len;
    bit is_atr_done = 0;
    unsigned char current_card = 0; 
    unsigned int current_fid = 0x3F00;
    unsigned char current_df = 0x00; // 0x00=MF, 0x10=7F10, 0x20=7F20, 0x25=7F25
    
    Measure_Clock_And_Init();

    while (1) 
    {
        RST_GSM = RST_Phone;
        
        if (RST_Phone == 0) {
            while (RST_Phone == 0) { RST_GSM = 0; }
            is_atr_done = 0;
            current_card = 0; 
            current_fid = 0x3F00;
            current_df = 0x00;
        }

        if (!is_atr_done) 
        {
            static const unsigned char code AU_ATR[] = {SKS_AU_ATR_BYTES};
            Delay_Ticks(50000); Delay_Ticks(50000); 
            Send_Code_Bytes(AU_ATR, 13, T_DATA);
            is_atr_done = 1;
        }
        else 
        {
            if (IO_Phone == 0) 
            {
                unsigned char ins, p1, p2, le, cla;
                len = Receive_Burst_Phone();  
                if (len == 1 && buffer[0] == 0xFF) continue;
                if (len < 5 || (buffer[0] == 0xFF && len < 6)) continue;
                
                {
                    unsigned char offset = (buffer[0] == 0xFF) ? 1 : 0;
					cla = buffer[offset]; // 提取 CLA
                    ins = buffer[offset + 1]; 
                    p1 = buffer[offset + 2]; 
                    p2 = buffer[offset + 3]; 
                    le = buffer[offset + 4];
                }
				
                // ==========================================
                // 拦截 MANAGE CHANNEL (管理逻辑通道) 指令：00 70 00 00 01
                // ==========================================
                if (cla == 0x00 && ins == 0x70) 
                {
                    buffer[0] = ins; 
                    Send_Burst_Phone(1); // 1. 发送 ACK (0x70)，告诉手机准备回传数据

                    // ------------------------------------------
                    // 【模式 1：成功，分配通道 1】(当前生效)
                    // ------------------------------------------
                    // buffer[0] = 0x01;  // 返回分配到的逻辑通道号 (0x01)
                    // Send_Burst_Phone(1);
                    // buffer[0] = 0x90; buffer[1] = 0x00; 
                    // Send_Burst_Phone(2); // 返回 SW1 SW2 = 90 00 (执行成功)

                    // ------------------------------------------
                    // 【模式 2：失败，拒绝分配通道】(需要时取消注释，并注释掉模式1)
                    // ------------------------------------------
                    // 68 81: Logical channel not supported (不支持逻辑通道机制)
                    // 6A 81: Function not supported (不支持该功能)
                    
                    buffer[0] = 0x68; buffer[1] = 0x81; 
                    Send_Burst_Phone(2); // 拒绝时不需要发数据，直接发错误码
                    
                    continue; // 指令处理完毕，跳出本次循环
                }
                
                // 1. 拦截 SELECT FILE (A4)
                if (ins == 0xA4 && le == 0x02) 
                {
                    unsigned char fid_h, fid_l;
                    
                    buffer[0] = 0xA4; Send_Burst_Phone(1); 
                    len = Receive_Burst_Phone(); 
                    
                    if (len >= 2) 
                    {
                        unsigned char offset = (buffer[0] == 0xFF) ? 1 : 0;
                        fid_h = buffer[offset]; fid_l = buffer[offset + 1];
                        current_fid = (fid_h << 8) | fid_l;
                        
                        // 动态目录状态机追踪
                        if (current_fid == 0x3F00) current_df = 0x00;
                        else if (current_fid == 0x7F10) current_df = 0x10;
                        else if (current_fid == 0x7F20) current_df = 0x20;
                        else if (current_fid == 0x7F25) current_df = 0x25;

                        // ==========================================
                        // 📡 核心修复：根据“当前所在目录(current_df)”来路由
                        // 只要身处 7F20(GSM) 目录，所有指令全部透传给物理 GSM 卡！
                        // ==========================================
                        if (current_df == 0x20) {
                            current_card = 1; // 轨道永久锁定在 GSM 卡
                            buffer[0] = cla; buffer[1] = 0xA4; buffer[2] = p1; buffer[3] = p2; buffer[4] = 0x02;
                            Send_Burst_GSM(5);
                            len = Receive_Burst_GSM(); 
                            
                            if (len == 1) {
                                buffer[0] = fid_h; buffer[1] = fid_l; Send_Burst_GSM(2);
                                Proxy_Response_GSM_to_phone();
                            } else if (len > 0) {
                                Send_Burst_Phone(len);
                            }
                        } else {
                            current_card = 0; // 只要不是 GSM 目录，全归虚拟 au 卡管
                            if (current_fid == 0x3F00 || current_fid == 0x7F25 || current_fid == 0x7F10) {
                                buffer[0] = 0x9F; buffer[1] = 0x20; Send_Burst_Phone(2); 
                            } else {
                                unsigned char idx = Find_File(current_df, current_fid);
                                if (idx != 0xFF) {
                                    // EF 响应长度严格设为 0x0F (15字节)
                                    buffer[0] = 0x9F; buffer[1] = 0x0F; Send_Burst_Phone(2); 
                                } else {
                                    buffer[0] = 0x94; buffer[1] = 0x04; Send_Burst_Phone(2); 
                                }
                            }
                        }
					}
                } 
                // 2. 内部虚拟卡处理逻辑
                else if (current_card == 0) 
                {
                    if (ins == 0xC0) 
                    {
                        unsigned char i, idx, rlen; 
                        buffer[0] = ins; Send_Burst_Phone(1); // 补发 ACK

                        for (i = 0; i < le; i++) buffer[i] = 0x00; 
                        
                        if (current_fid == 0x3F00 || current_fid == 0x7F25 || current_fid == 0x7F10 || current_fid == 0x7F20) {
                            buffer[4] = current_fid >> 8; 
                            buffer[5] = current_fid & 0xFF;
                            buffer[6] = (current_fid == 0x3F00) ? 0x01 : 0x02;
                            buffer[12]= 0x13; buffer[13]= 0x93;
                            
                            // DF/MF 专属长度分配
                            if (current_fid == 0x3F00) buffer[15] = 0x03;
                            else if (current_fid == 0x7F20) buffer[15] = 0x1A;
                            else if (current_fid == 0x7F10) buffer[15] = 0x0A;
                            else buffer[15] = 0x35;

                            buffer[16]= 0x04;
                            buffer[18]= 0x83; buffer[19]= 0x8A; buffer[20]= 0x83; buffer[21]= 0x8A;
                            if (le > 23) buffer[23] = 0x03;
                            
                            for (i = 0; i < le; i++) { buffer[0] = buffer[i]; Send_Burst_Phone(1); }
                        } else {
                            idx = Find_File(current_df, current_fid);
                            if (idx != 0xFF) {
                                rlen = au_files[idx].record_len;
                                
                                buffer[2] = au_files[idx].size >> 8; 
                                buffer[3] = au_files[idx].size & 0xFF;
                                buffer[4] = current_fid >> 8; 
                                buffer[5] = current_fid & 0xFF;
                                buffer[6] = 0x04; 
                                
                                buffer[8] = au_files[idx].desc; 
                                
                                buffer[10]= 0x44; buffer[11]= 0x01; buffer[12]= 0x02;
                                
                                if (rlen > 0) {
                                    buffer[13] = 0x01; 
                                    buffer[14] = rlen;
                                }

                                // ==========================================
                                // 【新增修复】：针对 7F25 目录下的 6F21 修正为线性文件
                                // ==========================================
                                if (current_df == 0x25 && current_fid == 0x6F21) {
                                    buffer[7]  = 0x40; // 状态
                                    buffer[8]  = 0x11; // 描述
                                    buffer[9]  = 0x10; // 特定长度
                                    buffer[13] = 0x03; // 必须是 0x03 (Linear Fixed)，不能是 0x01
                                }
                                // ==========================================
                                
                                for (i = 0; i < le; i++) { buffer[0] = buffer[i]; Send_Burst_Phone(1); }
                            }
                        }
                        buffer[0] = 0x90; buffer[1] = 0x00; Send_Burst_Phone(2);
                    }
                    else if (ins == 0xB0 || ins == 0xB2) 
                    {
                        unsigned char idx, type; 
                        unsigned int offset, read_len; // 【修复】变量提前声明

                        buffer[0] = ins; Send_Burst_Phone(1); // 补发 ACK

                        // 【核心修复】：Le = 0x00 代表要求读取 256 个字节！
                        read_len = (le == 0) ? 256 : le;

                        idx = Find_File(current_df, current_fid);
                        if (idx != 0xFF) {
                            type = au_files[idx].type;
                            if (type == T_6F28) {
                                if (p1 == 1) Send_Code_Bytes(rec_6F28_1, read_len, T_DATA); 
                                else         Send_Code_Bytes(0, read_len, T_00); 
                            } else if (type == T_DATA) {
                                // 完美支持偏移量大于 255 的情况 (p1是高字节，p2是低字节)
                                offset = (ins == 0xB0) ? ((p1 << 8) | p2) : 0;
                                Send_Code_Bytes(au_files[idx].data_ptr + offset, read_len, T_DATA);
                            } else {
                                // ==========================================
                                // 【定制史诗级修复】：处理 6FE9 超大文件分段请求
                                // ==========================================
                                if (current_fid == 0x6FE9 && ins == 0xB0) {
                                    offset = (p1 << 8) | p2;
                                    if (offset == 0x0000) {
                                        buffer[0] = 0x01; Send_Burst_Phone(1);
                                        Send_Code_Bytes(0, read_len - 1, T_FF);
                                    } else if (offset == 0x0100) {
                                        Send_Code_Bytes(file_6FE9_0100, read_len, T_DATA);
                                    } else if (offset == 0x0200) {
                                        Send_Code_Bytes(file_6FE9_0200, read_len, T_DATA);
                                    } else if (offset == 0x0300) {
                                        Send_Code_Bytes(file_6FE9_0300, read_len, T_DATA);
                                    } else if (offset == 0x0400) {
                                        Send_Code_Bytes(file_6FE9_0400, read_len, T_DATA);
                                    } else if (offset == 0x0500) {
                                        Send_Code_Bytes(file_6FE9_0500, read_len, T_DATA);
                                    } else if (offset == 0x0700) {
                                        Send_Code_Bytes(file_6FE9_0700_32B, 32, T_DATA);
                                        Send_Code_Bytes(0, read_len - 32, T_FF);
									} else if (offset == 0x0B00) {
                                        // 极致节省 Flash 优化：只发送 0x0BF8 处的一个字节，其余填充 FF
                                        Send_Code_Bytes(0, 248, T_FF);              // 发送 0x0B00 ~ 0x0BF7 的 248字节 FF
                                        Send_Code_Bytes(file_6FE9_0BF8, 1, T_DATA); // 发送 0x0BF8 的 1字节真实数据 (0xA5)
                                        Send_Code_Bytes(0, read_len - 249, T_FF);   // 发送剩下的 7字节 FF 凑齐 256 字节
                                    } else {
                                        // 涵盖 0x0600(1536), 0x0800, 0x0900 及之后全部回 FF
                                        Send_Code_Bytes(0, read_len, T_FF);
                                    }
                                }
                                // 【定制修复 2】：6F3C、6F47 读取记录，第一字节强行回 0x00，剩下的回 FF
                                else if ((current_fid == 0x6F3C || current_fid == 0x6F47) && ins == 0xB2) {
                                    buffer[0] = 0x00; Send_Burst_Phone(1);
                                    Send_Code_Bytes(0, read_len - 1, T_FF);
                                }
                                else {
                                    Send_Code_Bytes(0, read_len, type); 
                                }
                            }
                            buffer[0] = 0x90; buffer[1] = 0x00; Send_Burst_Phone(2);
                        } else {
                            buffer[0] = 0x94; buffer[1] = 0x04; Send_Burst_Phone(2);
                        }
                    }
					// ==========================================
                    // 增加 ins == 0x10 (TERMINAL PROFILE 终端配置) 和 0x20 (VERIFY PIN)
                    // 这些都是手机向卡片发送数据的指令，直接当做 Fake Write 处理
                    // ==========================================
                    else if (ins == 0xD6 || ins == 0xDC || ins == 0x10 || ins == 0x20 || ins == 0xDE) 
                    {
                        buffer[0] = ins; Send_Burst_Phone(1);    // 1. 回复 ACK，告诉手机"我准备好了，发数据吧"
                        Receive_Burst_Phone();                   // 2. 黑洞吸收：把手机发来的数据负载全部吸走
                        
                        if (ins == 0xDE) 
                        {
                            // 对于 KDDI au 私有命令，不能直接回 90 00
                            // 返回 9F 01 引诱手机发 GET RESPONSE
                            buffer[0] = 0x9F; buffer[1] = 0x01; Send_Burst_Phone(2);
                            
                            // 强行在此处等候并拦截紧接着的 GET RESPONSE (A0 C0 00 00 01)
                            len = Receive_Burst_Phone();
                            if (len == 1 && buffer[0] == 0xFF) {
                                len = Receive_Burst_Phone();     // 容忍并吞掉前导的 0xFF 空闲字节
                            }
                            
                            if (len >= 5) {
                                unsigned char offset = (buffer[0] == 0xFF) ? 1 : 0;
                                if (buffer[offset + 1] == 0xC0) {
                                    buffer[0] = 0xC0; Send_Burst_Phone(1);   // 回复 ACK(C0)
                                    buffer[0] = 0x11; Send_Burst_Phone(1);   // 【核心】返回鉴权通过/就绪标志 0x11
                                    buffer[0] = 0x90; buffer[1] = 0x00; Send_Burst_Phone(2); // 最终发送 90 00
                                }
                            }
                        } 
                        else 
                        {
                            // 3. 其他常规 Fake Write 指令，依旧直接回报成功
                            buffer[0] = 0x90; buffer[1] = 0x00; Send_Burst_Phone(2); 
                        }
                    }
                    else if (ins == 0xF2) 
                    {
                        unsigned char i; 
                        unsigned int status_fid; // 【新增】用于临时存储当前所在的 DF/MF 目录ID

                        buffer[0] = ins; Send_Burst_Phone(1); // 补发 ACK

                        // 【核心修复 1】：根据当前记录的 df 状态，推导出对应的目录ID
                        if (current_df == 0x00) status_fid = 0x3F00;
                        else if (current_df == 0x10) status_fid = 0x7F10;
                        else if (current_df == 0x20) status_fid = 0x7F20;
                        else if (current_df == 0x25) status_fid = 0x7F25;
                        else status_fid = 0x3F00; // 兜底保护

                        for (i = 0; i < le; i++) buffer[i] = 0x00;
                        
                        // 【核心修复 2】：这里必须返回 status_fid (目录)，绝对不能返回 current_fid (具体文件)
                        buffer[4] = status_fid >> 8; 
                        buffer[5] = status_fid & 0xFF;
                        buffer[6] = (status_fid == 0x3F00) ? 0x01 : 0x02; // 3F00是MF(01)，其他是DF(02)
                        buffer[12]= 0x13; buffer[13]= 0x93;
                        
                        // 目录专属特性分配
                        if (status_fid == 0x3F00) buffer[15] = 0x03;
                        else if (status_fid == 0x7F20) buffer[15] = 0x1A;
                        else if (status_fid == 0x7F10) buffer[15] = 0x0A;
                        else buffer[15] = 0x35; // 7F25 属性长度
                        
                        buffer[16]= 0x04;
                        buffer[18]= 0x83; buffer[19]= 0x8A; buffer[20]= 0x83; buffer[21]= 0x8A;
                        
                        for (i = 0; i < le; i++) { buffer[0] = buffer[i]; Send_Burst_Phone(1); }
                        buffer[0] = 0x90; buffer[1] = 0x00; Send_Burst_Phone(2);
                    }
                }
                // 3. 走真实 GSM 卡代理
                else 
                {
                    buffer[0] = cla; buffer[1] = ins; buffer[2] = p1; buffer[3] = p2; buffer[4] = le;
                    Send_Burst_GSM(5); // 发送5字节指令头给物理卡
                    
                    // 拦截"向卡片写入数据"的指令 (带有数据载荷的请求)
                    // D6(写二进制), DC(写记录), 20(验证PIN), 24/26/28(改PIN), 2C(解锁PUK), 88(基站鉴权计算)
                    if (ins == 0xD6 || ins == 0xDC || ins == 0x20 || ins == 0x24 || 
                        ins == 0x26 || ins == 0x28 || ins == 0x2C || ins == 0x32 || 
                        ins == 0x88 || ins == 0xA2) 
                    {
                        // 1. 等待物理GSM卡发出的 ACK (如 0xD6 或 0x60)
                        len = Receive_Burst_GSM(); 
                        if (len > 0) {
                            // 2. 将 ACK 转发给手机，告诉手机可以发数据了
                            Send_Burst_Phone(len); 
                            
                            // 如果正常收到了 1 字节 ACK（或者特殊空闲码）
                            if (len == 1 || (len == 2 && buffer[0] == 0x60)) { 
                                // 3. 接收手机发来的 Payload 数据 (如TMSI、鉴权RAND等)
                                len = Receive_Burst_Phone(); 
                                if (len > 0) {
                                    // 4. 将 Payload 完整转发给物理GSM卡
                                    Send_Burst_GSM(len); 
                                }
                                // 5. 最后，等待物理GSM卡保存完毕后返回的 SW1 SW2 状态码，透传给手机
                                Proxy_Response_GSM_to_phone();
                            }
                        }
                    }
                    else 
                    {
                        // 对于 READ BINARY (B0), GET RESPONSE (C0), STATUS (F2) 等直接读取的指令
                        // 维持原有的简单长流透传
                        Proxy_Response_GSM_to_phone();
                    }
                }
            }
        }
    }
}

