function [csvFile, fig] = live_experiment(port, durationSeconds, runLabel, options)
%LIVE_EXPERIMENT Display live temperatures and load counts while saving CSV.
% Run this file, or call live_experiment("COM3",180,"experiment").
% Close PlatformIO Serial Monitor first. No firmware change is required.
% ReplayFile/ReplaySpeed/OutputRoot are optional offline-validation settings.
arguments
    port (1,1) string = "COM3"
    durationSeconds (1,1) double {mustBePositive,mustBeFinite} = 180
    runLabel (1,1) string = "experiment"
    options.ReplayFile (1,1) string = ""
    options.ReplaySpeed (1,1) double {mustBePositive,mustBeFinite} = 1
    options.OutputRoot (1,1) string = ""
end

root = fileparts(fileparts(mfilename('fullpath')));
if strlength(options.OutputRoot) > 0, root = char(options.OutputRoot); end
label = regexprep(char(runLabel),'[^A-Za-z0-9_-]','_');
if isempty(label), label = 'experiment'; end
replay = strlength(options.ReplayFile) > 0;
if replay, label = ['OFFLINE_REPLAY_' label]; end
stamp = char(datetime('now','Format','yyyyMMdd_HHmmss_SSS'));
% Group by test name, with a fresh subfolder for every run of that name.
testFolder = fullfile(root,'results','live result',label);
runFolder = fullfile(testFolder,stamp);
suffix = 1;
while isfolder(runFolder)
    runFolder = fullfile(testFolder,sprintf('%s_%02d',stamp,suffix));
    suffix = suffix+1;
end
mkdir(runFolder);
csvFile = fullfile(runFolder,'data.csv');

device = [];
replayHandle = -1;
fig = [];
rows = 0;
reason = 'interrupted';
firstStamp = NaN;
lastStamp = NaN;
wrapOffset = 0;
lastElapsed = NaN;
started = false;
clock = tic;
startClock = 0;
lastValidClock = 0;
firstUtc = '';
lastUtc = '';
buffer = '';
% Keep cleanup state in a handle object, independent of this function workspace.
% This also releases the COM port and writes run notes on Ctrl+C or an error.
state = containers.Map('KeyType','char','ValueType','any');
state('device') = [];
state('replayHandle') = -1;
state('fig') = [];
state('csvFile') = csvFile;
state('notesFile') = fullfile(runFolder,'run_notes.json');
state('metadata') = struct('run_label',char(runLabel),'requested_duration_s',durationSeconds, ...
    'serial_port',char(port),'baud',9600,'status','interrupted','row_count',0, ...
    'last_elapsed_s',NaN,'first_received_utc','','last_received_utc','', ...
    'offline_replay',replay,'load_cell_units','uncalibrated ADC counts');
guard = onCleanup(@()cleanupLive(state)); %#ok<NASGU>

if replay
    replayHandle = fopen(options.ReplayFile,'r');
    state('replayHandle') = replayHandle;
    if replayHandle < 0, error('ME315:Replay','Cannot open replay file.'); end
else
    fprintf('Opening %s at 9600 baud. Close other serial monitors first.\n',port);
    device = serialport(port,9600,'Timeout',0.2);
    state('device') = device;
    flush(device,'input');
end
header = ['elapsed_s,esp32_ms,received_utc,tc1_c,tc1_status,tc2_c,tc2_status,' ...
    'tc3_c,tc3_status,tc4_c,tc4_status,hx711_raw_counts,hx711_zeroed_counts,' ...
    'hx711_samples,hx711_status,tare_status'];
writeLine(csvFile,header,'w');

fig = figure('Name','ME315 live experiment','Color','w','Position',[100 100 1050 750]);
state('fig') = fig;
setappdata(fig,'stopRequested',false);
set(fig,'CloseRequestFcn',@(~,~)setappdata(fig,'stopRequested',true));
layout = tiledlayout(fig,2,1,'TileSpacing','compact','Padding','compact');
layout.OuterPosition = [0 0.06 1 0.94];
tcAxes = nexttile(layout);
colors = lines(4);
traces = gobjects(1,4);
for channel = 1:4
    traces(channel) = animatedline(tcAxes,'Color',colors(channel,:), ...
        'LineWidth',1.4,'DisplayName',sprintf('TC%d',channel));
end
grid(tcAxes,'on');
xlabel(tcAxes,'Elapsed time (min)'); ylabel(tcAxes,'Temperature (deg C)');
title(tcAxes,'Four thermocouples'); legend(tcAxes,'show','Location','best');
xlim(tcAxes,[0 durationSeconds/60]);
hxAxes = nexttile(layout);
hxTrace = animatedline(hxAxes,'Color',colors(1,:),'LineWidth',1.3);
grid(hxAxes,'on');
xlabel(hxAxes,'Elapsed time (min)'); ylabel(hxAxes,'Raw ADC counts');
title(hxAxes,'Load cell (uncalibrated)'); xlim(hxAxes,[0 durationSeconds/60]);
uicontrol(fig,'Style','pushbutton','String','Stop and save', ...
    'Units','normalized','Position',[0.81 0.01 0.17 0.04], ...
    'Callback',@(~,~)setappdata(fig,'stopRequested',true));
title(layout,[label ' | waiting for sensor data...'],'Interpreter','none');
drawnow;
% Do not count UI setup time against the startup timeout.
clock = tic;
fprintf('CSV: %s\n',csvFile);

while true
    drawnow limitrate;
    if ~isgraphics(fig) || getappdata(fig,'stopRequested')
        reason = 'stopped early'; break;
    end
    now = toc(clock);
    if started && now-startClock >= durationSeconds
        reason = 'complete'; break;
    end
    if ~started && now > 20
        error('ME315:NoData','No sensor readings received. Check COM port, firmware and 9600 baud.');
    end
    if started && now-lastValidClock > 10 && ~replay
        error('ME315:Stalled','Sensor stream stopped. Earlier data are saved in the CSV.');
    end

    if replay
        text = fgetl(replayHandle);
        if ~ischar(text), reason = 'replay ended'; break; end
        pendingLines = {text};
    else
        if device.NumBytesAvailable == 0, pause(0.02); continue; end
        bytes = read(device,device.NumBytesAvailable,'uint8');
        buffer = [buffer reshape(char(bytes),1,[])]; %#ok<AGROW>
        if numel(buffer) > 16384
            error('ME315:Serial','Serial data have no valid line endings. Check baud rate.');
        end
        pendingLines = {};
        positions = find(buffer == char(10));
        beginning = 1;
        for position = positions
            pendingLines{end+1} = buffer(beginning:position-1); %#ok<AGROW>
            beginning = position+1;
        end
        buffer = buffer(beginning:end);
    end

    finished = false;
    for index = 1:numel(pendingLines)
        row = parse_experiment_line(pendingLines{index});
        if isempty(row), continue; end
        if ~isnan(lastStamp) && row.esp32_ms < lastStamp
            if lastStamp > hex2dec('F0000000') && row.esp32_ms < hex2dec('0FFFFFFF')
                wrapOffset = wrapOffset + 2^32;
            else
                error('ME315:Reset','ESP32 reset during recording. Earlier data are saved.');
            end
        end
        if ~started
            started = true;
            firstStamp = row.esp32_ms;
            startClock = toc(clock);
            fprintf('Recording started: %.0f seconds.\n',durationSeconds);
        end
        elapsed = (row.esp32_ms+wrapOffset-firstStamp)/1000;
        if replay && elapsed < durationSeconds
            pause(max(0,elapsed/options.ReplaySpeed-(toc(clock)-startClock)));
        end
        if elapsed >= durationSeconds || toc(clock)-startClock >= durationSeconds
            reason = 'complete'; finished = true; break;
        end
        utc = char(datetime('now','TimeZone','UTC','Format',"yyyy-MM-dd'T'HH:mm:ss.SSSXXX"));
        if rows == 0, firstUtc = utc; end
        lastUtc = utc;
        row.elapsed_s = elapsed;
        row.received_utc = utc;
        values = struct2cell(row);
        for item = 1:numel(values)
            if isnumeric(values{item})
                if isnan(values{item}), values{item} = '';
                else, values{item} = sprintf('%.12g',values{item}); end
            end
        end
        % Close after every append, preserving all earlier rows on Ctrl+C/error.
        writeLine(csvFile,strjoin(values,','),'a');
        rows = rows+1;
        metadata = state('metadata');
        metadata.row_count = rows;
        metadata.last_elapsed_s = elapsed;
        metadata.first_received_utc = firstUtc;
        metadata.last_received_utc = lastUtc;
        state('metadata') = metadata;
        if ~isnan(lastElapsed) && elapsed-lastElapsed > 1.5
            for channel = 1:4, addpoints(traces(channel),(elapsed+lastElapsed)/120,NaN); end
            addpoints(hxTrace,(elapsed+lastElapsed)/120,NaN);
        end
        for channel = 1:4
            addpoints(traces(channel),elapsed/60,row.(sprintf('tc%d_c',channel)));
        end
        addpoints(hxTrace,elapsed/60,row.hx711_raw_counts);
        lastElapsed = elapsed;
        lastStamp = row.esp32_ms;
        lastValidClock = toc(clock);
        status = sprintf('%s | %.0f / %.0f s | %d rows',label,elapsed,durationSeconds,rows);
        title(layout,status,'Interpreter','none');
        title(hxAxes,['Load cell (uncalibrated) | ' row.hx711_status],'Interpreter','none');
        drawnow limitrate;
    end
    if finished, break; end
end

metadata = state('metadata');
metadata.status = reason;
state('metadata') = metadata;
if isgraphics(fig)
    title(layout,sprintf('%s | %s | %d rows',label,reason,rows),'Interpreter','none');
    drawnow;
    exportgraphics(fig,fullfile(runFolder,'graph.png'),'Resolution',200);
end
fprintf('%s. Saved %d rows: %s\n',reason,rows,csvFile);
end

function cleanupLive(state)
device = state('device');
if ~isempty(device), delete(device); end
handle = state('replayHandle');
if handle >= 0, fclose(handle); end
fig = state('fig');
if isgraphics(fig)
    set(fig,'CloseRequestFcn','closereq');
    set(findobj(fig,'Style','pushbutton'),'Enable','off');
end
if isfile(state('csvFile'))
    writeLine(state('notesFile'),jsonencode(state('metadata')),'w');
end
end

function writeLine(path,text,mode)
handle = fopen(path,mode);
if handle < 0, error('ME315:File','Cannot write %s',path); end
guard = onCleanup(@()fclose(handle)); %#ok<NASGU>
count = fprintf(handle,'%s\n',text);
if count <= 0, error('ME315:Write','Writing failed: %s',path); end
end
