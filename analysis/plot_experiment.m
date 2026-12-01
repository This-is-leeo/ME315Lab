function [data, fig] = plot_experiment(csvFile, resultsFolder)
%PLOT_EXPERIMENT Open a saved experiment CSV and plot it; no device connection.
% Run this file to choose a CSV, or call plot_experiment("path/to/run.csv").
% Requires MATLAB R2020a or newer. No additional toolboxes required.

repoRoot = fileparts(fileparts(mfilename('fullpath')));
if nargin < 1 || strlength(string(csvFile)) == 0
    [name, folder] = uigetfile(fullfile(repoRoot, 'data', 'raw', '*.csv'), ...
        'Select a recorded experiment');
    if isequal(name, 0)
        data = table();
        fig = [];
        return;
    end
    csvFile = fullfile(folder, name);
end

numericNames = {'elapsed_s','esp32_ms','tc1_c','tc2_c','tc3_c','tc4_c', ...
    'hx711_raw_counts','hx711_zeroed_counts','hx711_samples'};
statusNames = {'tc1_status','tc2_status','tc3_status','tc4_status', ...
    'hx711_status','tare_status'};
opts = detectImportOptions(csvFile, 'VariableNamingRule', 'preserve');
required = [numericNames, statusNames];
if ~all(ismember(required, opts.VariableNames))
    error('ME315:Columns', 'Choose a CSV produced by acquisition/record_experiment.py.');
end
opts = setvartype(opts, numericNames, 'double');
opts = setvartype(opts, statusNames, 'string');
data = readtable(csvFile, opts);
if isempty(data)
    error('ME315:Empty', 'This recording has no measurement rows.');
end
if any(~isfinite(data.elapsed_s)) || any(diff(data.elapsed_s) < 0)
    error('ME315:Time', 'Recording timestamps must be finite and nondecreasing.');
end

temperatures = data{:, {'tc1_c','tc2_c','tc3_c','tc4_c'}};
for channel = 1:4
    good = strcmp(data.(sprintf('tc%d_status', channel)), "OK");
    temperatures(~good, channel) = NaN; % Gaps, never zero-filled errors.
end
hxGood = strcmp(data.hx711_status, "OK");
raw = data.hx711_raw_counts;
raw(~hxGood) = NaN;
zeroed = data.hx711_zeroed_counts;
zeroed(~hxGood | ~strcmp(data.tare_status, "SET")) = NaN;

fig = figure('Name', 'ME315 recorded experiment', 'Color', 'w', ...
    'Position', [100 100 1000 700]);
layout = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
temperatureAxes = nexttile(layout);
plot(temperatureAxes, data.elapsed_s / 60, temperatures, 'LineWidth', 1.4);
grid(temperatureAxes, 'on');
xlabel(temperatureAxes, 'Elapsed time (min)');
ylabel(temperatureAxes, 'Temperature (deg C)');
title(temperatureAxes, 'Four thermocouples');
legend(temperatureAxes, {'TC1','TC2','TC3','TC4'}, 'Location', 'best');

loadAxes = nexttile(layout);
plot(loadAxes, data.elapsed_s / 60, raw, 'LineWidth', 1.2);
hold(loadAxes, 'on');
labels = {'Raw ADC counts'};
if any(isfinite(zeroed))
    plot(loadAxes, data.elapsed_s / 60, zeroed, 'LineWidth', 1.2);
    labels{end+1} = 'Zeroed ADC counts';
end
grid(loadAxes, 'on');
xlabel(loadAxes, 'Elapsed time (min)');
ylabel(loadAxes, 'ADC counts');
title(loadAxes, 'Load cell (uncalibrated)');
legend(loadAxes, labels, 'Location', 'best');
linkaxes([temperatureAxes loadAxes], 'x');
if data.elapsed_s(end) > data.elapsed_s(1)
    xlim(temperatureAxes, [data.elapsed_s(1) data.elapsed_s(end)] / 60);
end
[~, runName] = fileparts(csvFile);
title(layout, runName, 'Interpreter', 'none');

if nargin < 2
    resultsFolder = fullfile(repoRoot, 'results', 'experiment_plots');
end
if ~isfolder(resultsFolder), mkdir(resultsFolder); end
% A new suffix preserves any previous plot exported from the same recording.
suffix = char(datetime('now', 'Format', 'yyyyMMdd_HHmmss_SSS'));
imagePath = fullfile(resultsFolder, [runName '_' suffix '.png']);
exportgraphics(fig, imagePath, 'Resolution', 200);
fprintf('Plotted %d rows covering %.1f seconds.\n', height(data), ...
    data.elapsed_s(end) - data.elapsed_s(1));
fprintf('Invalid TC rows: %d, %d, %d, %d. Invalid HX711 rows: %d.\n', ...
    sum(~strcmp(data.tc1_status,"OK")), sum(~strcmp(data.tc2_status,"OK")), ...
    sum(~strcmp(data.tc3_status,"OK")), sum(~strcmp(data.tc4_status,"OK")), sum(~hxGood));
fprintf('Graph saved: %s\n', imagePath);
end
