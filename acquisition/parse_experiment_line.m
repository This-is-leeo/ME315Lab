function row = parse_experiment_line(line)
%PARSE_EXPERIMENT_LINE Parse the existing firmware stream; [] means skip text.
row = [];
parts = strsplit(strtrim(char(line)), ' | ', 'CollapseDelimiters', false);
if numel(parts) < 6, return; end
stamp = regexp(parts{1}, '^(\d+) ms$', 'tokens', 'once');
if isempty(stamp) || str2double(stamp{1}) > 2^32-1, return; end
candidate = struct('elapsed_s', NaN, 'esp32_ms', str2double(stamp{1}), ...
    'received_utc', '');
for channel = 1:4
    token = regexp(parts{channel+1}, ...
        sprintf('^TC%d=(-?\\d+(?:\\.\\d+)? C|OPEN|WIRING_ERROR(?:\\(0x[0-9A-Fa-f]{4}\\))?)$', channel), ...
        'tokens', 'once');
    if isempty(token), return; end
    value = token{1};
    candidate.(sprintf('tc%d_c',channel)) = NaN;
    if endsWith(value, ' C')
        candidate.(sprintf('tc%d_c',channel)) = str2double(value(1:end-2));
        candidate.(sprintf('tc%d_status',channel)) = 'OK';
    else
        candidate.(sprintf('tc%d_status',channel)) = value;
    end
end
candidate.hx711_raw_counts = NaN;
candidate.hx711_zeroed_counts = NaN;
candidate.hx711_samples = NaN;
candidate.hx711_status = '';
candidate.tare_status = 'UNKNOWN';
raw = regexp(parts{6}, '^HX711 raw=(-?\d+)$', 'tokens', 'once');
if ~isempty(raw)
    if numel(parts) ~= 8, return; end
    count = regexp(parts{8}, '^samples=(\d+)$', 'tokens', 'once');
    zeroed = regexp(parts{7}, '^zeroed=(-?\d+) counts$', 'tokens', 'once');
    tare = regexp(parts{7}, '^tare=(NOT_SET|PENDING)$', 'tokens', 'once');
    if isempty(count) || str2double(count{1}) == 0 || (isempty(zeroed) && isempty(tare))
        return;
    end
    candidate.hx711_raw_counts = str2double(raw{1});
    candidate.hx711_samples = str2double(count{1});
    candidate.hx711_status = 'OK';
    if ~isempty(zeroed)
        candidate.hx711_zeroed_counts = str2double(zeroed{1});
        candidate.tare_status = 'SET';
    else
        candidate.tare_status = tare{1};
    end
else
    status = regexp(parts{6}, '^HX711=(NO_DATA|SATURATED) \([^\r\n]*\)$', 'tokens', 'once');
    if numel(parts) ~= 6 || isempty(status), return; end
    candidate.hx711_status = status{1};
    if strcmp(status{1}, 'NO_DATA'), candidate.hx711_samples = 0; end
end
row = candidate;
end
