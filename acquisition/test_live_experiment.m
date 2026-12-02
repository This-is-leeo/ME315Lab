function test_live_experiment()
%TEST_LIVE_EXPERIMENT Offline parser, live chart, CSV and interruption checks.
% No serial port is opened. Synthetic files stay in the temporary directory.
folder = fullfile(tempdir,'ME315-live-validation');
if ~isfolder(folder), mkdir(folder); end
oldVisibility = get(groot,'DefaultFigureVisible');
set(groot,'DefaultFigureVisible','off');
guard = onCleanup(@()set(groot,'DefaultFigureVisible',oldVisibility)); %#ok<NASGU>

line = '1000 ms | TC1=0.00 C | TC2=25.50 C | TC3=26.00 C | TC4=27.00 C | HX711 raw=-123 | zeroed=-456 counts | samples=10';
row = parse_experiment_line(line);
assert(row.tc1_c == 0 && row.hx711_raw_counts == -123 && row.hx711_zeroed_counts == -456);
assert(strcmp(row.tare_status,'SET'));
assert(isempty(parse_experiment_line('Tare complete.')));
assert(isempty(parse_experiment_line(line(1:end-4))));
assert(isempty(parse_experiment_line(strrep(line,'TC2=','TC3='))));

replayFile = fullfile(folder,'synthetic_serial.txt');
handle = fopen(replayFile,'w');
fprintf(handle,'Startup message\n');
for index = 0:180
    if index == 100, continue; end % A genuine timestamp gap, no fabricated row.
    tc1 = sprintf('%.2f C',25+index/30);
    hx = sprintf('HX711 raw=%d | tare=NOT_SET | samples=10',10000+index);
    if index == 10, tc1 = 'WIRING_ERROR(0xFFFF)'; end
    if index == 11, hx = 'HX711=NO_DATA (check power/DT/SCK)'; end
    if index == 12, hx = 'HX711=SATURATED (check wiring/excitation/load)'; end
    fprintf(handle,'%d ms | TC1=%s | TC2=25.50 C | TC3=26.00 C | TC4=27.00 C | %s\n', ...
        1000+1000*index,tc1,hx);
end
fclose(handle);
% Exercise the default duration (180 seconds) without opening the default port.
[csvFile,fig] = live_experiment( ...
    ReplayFile=string(replayFile),ReplaySpeed=1000,OutputRoot=string(folder));
data = readtable(csvFile);
assert(height(data) == 179);
assert(data.elapsed_s(1) == 0 && data.elapsed_s(end) == 179);
assert(sum(isnan(data.tc1_c)) == 1);
assert(sum(isnan(data.hx711_raw_counts)) == 2);
runFolder = fileparts(csvFile);
assert(strcmp(fileparts(runFolder),fullfile(folder,'results','live result','OFFLINE_REPLAY_experiment')));
assert(isfile(fullfile(runFolder,'graph.png')));
metadata = jsondecode(fileread(fullfile(runFolder,'run_notes.json')));
assert(strcmp(metadata.status,'complete') && metadata.offline_replay);
assert(metadata.row_count == 179 && metadata.requested_duration_s == 180);
allAxes = findobj(fig,'Type','axes');
for ax = reshape(allAxes,1,[]), assert(isequal(xlim(ax),[0 3])); end
traces = findobj(fig,'Type','animatedline');
assert(numel(traces) == 5);
assert(strcmp(get(findobj(fig,'Style','pushbutton'),'Enable'),'off'));
close(fig);

% Reusing a test name creates another run folder and preserves the first CSV.
originalCsv = fileread(csvFile);
[repeatCsv,fig] = live_experiment( ...
    ReplayFile=string(replayFile),ReplaySpeed=1000,OutputRoot=string(folder));
assert(~strcmp(fileparts(repeatCsv),runFolder));
assert(strcmp(fileparts(fileparts(repeatCsv)),fileparts(runFolder)));
assert(strcmp(fileread(csvFile),originalCsv));
close(fig);

% A restarted device must not be combined into the same time series.
resetFile = fullfile(folder,'reset_serial.txt');
handle = fopen(resetFile,'w');
for stamp = [5000 6000 1000]
    fprintf(handle,'%s\n',regexprep(line,'^1000',num2str(stamp)));
end
fclose(handle);
failed = false;
try
    live_experiment('OFFLINE',180,'reset_validation', ...
        ReplayFile=string(resetFile),ReplaySpeed=1000,OutputRoot=string(folder));
catch exception
    failed = strcmp(exception.identifier,'ME315:Reset');
end
assert(failed);
files = dir(fullfile(folder,'results','live result','OFFLINE_REPLAY_reset_validation','*','data.csv'));
[~,latest] = max([files.datenum]);
partial = fullfile(files(latest).folder,files(latest).name);
assert(height(readtable(partial)) == 2);
metadata = jsondecode(fileread(fullfile(fileparts(partial),'run_notes.json')));
assert(metadata.row_count == 2 && ~strcmp(metadata.status,'complete'));
close all;
fprintf('Live MATLAB validation passed. Temporary artifacts: %s\n',folder);
end
