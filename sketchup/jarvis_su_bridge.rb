# JARVIS ↔ SketchUp холбоос. JARVIS энэ файлыг SketchUp-ын Plugins хавтсанд хуулна.
# __BRIDGE_DIR__\inbox\*.rb скриптийг ажиллуулж, үр дүнг outbox\*.json-д бичнэ.
require 'json'

module JarvisBridge
  DIR = '__BRIDGE_DIR__'
  @busy = false

  def self.tick
    File.write(File.join(DIR, 'heartbeat.txt'), Time.now.to_i.to_s)
    return if @busy || Sketchup.active_model.nil?
    Dir.glob(File.join(DIR, 'inbox', '*.rb')).sort.each do |path|
      @busy = true
      name = File.basename(path, '.rb')
      running = path + '.running'
      File.rename(path, running)
      result = { 'ok' => true }
      begin
        load running
      rescue Exception => e
        line = (e.backtrace || []).find { |l| l.include?('.running') } || ''
        result = { 'ok' => false, 'error' => "#{e.class}: #{e.message}", 'where' => line }
      ensure
        File.delete(running) if File.exist?(running)
        File.write(File.join(DIR, 'outbox', name + '.json'), JSON.generate(result))
        @busy = false
      end
    end
  rescue Exception => e
    @busy = false
    puts "JARVIS bridge: #{e.message}"
  end

  unless defined?(@started)
    @started = true
    Dir.mkdir(File.join(DIR, 'inbox')) unless Dir.exist?(File.join(DIR, 'inbox'))
    Dir.mkdir(File.join(DIR, 'outbox')) unless Dir.exist?(File.join(DIR, 'outbox'))
    UI.start_timer(1.0, true) { JarvisBridge.tick }
  end
end
